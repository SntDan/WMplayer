//! System transport controls. Worker callbacks only enqueue commands.
use std::{cell::RefCell, collections::VecDeque, sync::Mutex};
use windows::{
    core::{factory, Result, HSTRING},
    Foundation::{TimeSpan, TypedEventHandler},
    Media::*,
    Storage::Streams::{DataWriter, InMemoryRandomAccessStream, RandomAccessStreamReference},
    Win32::{
        Foundation::HWND,
        System::WinRT::{
            ISystemMediaTransportControlsInterop, RoInitialize, RoUninitialize,
            RO_INIT_SINGLETHREADED,
        },
    },
};
type Controls = SystemMediaTransportControls;
struct Session {
    controls: Controls,
    button: i64,
    seek: i64,
    art: Option<InMemoryRandomAccessStream>,
}
thread_local! {static SESSION:RefCell<Option<Session>>=const {RefCell::new(None)};}
static EVENTS: Mutex<VecDeque<i64>> = Mutex::new(VecDeque::new());

impl Session {
    fn new(hwnd: usize) -> Result<Self> {
        let factory = factory::<Controls, ISystemMediaTransportControlsInterop>()?;
        let controls: Controls = unsafe { factory.GetForWindow(HWND(hwnd as _))? };
        controls.SetIsPlayEnabled(true)?;
        controls.SetIsPauseEnabled(true)?;
        controls.SetIsNextEnabled(true)?;
        controls.SetIsPreviousEnabled(true)?;
        controls.SetIsStopEnabled(true)?;
        controls.SetIsEnabled(false)?;
        let button = controls.ButtonPressed(&TypedEventHandler::<
            Controls,
            SystemMediaTransportControlsButtonPressedEventArgs,
        >::new(|_, args| {
            use SystemMediaTransportControlsButton as B;
            let code = match args.ok()?.Button()? {
                B::Next => -11,
                B::Previous => -12,
                B::Stop => -13,
                B::Play => -46,
                B::Pause => -47,
                _ => return Ok(()),
            };
            if let Ok(mut events) = EVENTS.lock() {
                events.push_back(code);
            }
            Ok(())
        }))?;
        let mut session = Self {
            controls,
            button,
            seek: 0,
            art: None,
        };
        session.seek = session
            .controls
            .PlaybackPositionChangeRequested(&TypedEventHandler::<
                Controls,
                PlaybackPositionChangeRequestedEventArgs,
            >::new(|_, args| {
                let ticks = args.ok()?.RequestedPlaybackPosition()?.Duration;
                if let Ok(mut events) = EVENTS.lock() {
                    events.push_back(ticks.max(0) / 10000);
                }
                Ok(())
            }))?;
        Ok(session)
    }
    fn update(&mut self, v: &serde_json::Value) -> Result<()> {
        let c = &self.controls;
        let active = v["active"].as_bool() == Some(true);
        c.SetIsEnabled(active)?;
        if !active {
            return c.SetPlaybackStatus(MediaPlaybackStatus::Closed);
        }
        if let Some(t) = v.get("track") {
            let display = c.DisplayUpdater()?;
            display.ClearAll()?;
            self.art = None;
            display.SetType(MediaPlaybackType::Music)?;
            let p = display.MusicProperties()?;
            let text = |k: &str| HSTRING::from(t[k].as_str().unwrap_or(""));
            p.SetTitle(&text("title"))?;
            p.SetArtist(&text("artist"))?;
            p.SetAlbumTitle(&text("album"))?;
            p.SetTrackNumber(t["track_number"].as_u64().unwrap_or(0) as u32)?;
            display.Update()?;
        }
        c.SetPlaybackStatus(if v["playing"].as_bool() == Some(true) {
            MediaPlaybackStatus::Playing
        } else {
            MediaPlaybackStatus::Paused
        })?;
        let time = SystemMediaTransportControlsTimelineProperties::new()?;
        let span = |key: &str| TimeSpan {
            Duration: v[key].as_i64().unwrap_or(0) * 10000,
        };
        time.SetStartTime(TimeSpan::default())?;
        time.SetMinSeekTime(TimeSpan::default())?;
        time.SetEndTime(span("duration"))?;
        time.SetMaxSeekTime(span("duration"))?;
        time.SetPosition(span("position"))?;
        c.UpdateTimelineProperties(&time)
    }
    fn cover(&mut self, data: &[u8]) -> Result<()> {
        let stream = InMemoryRandomAccessStream::new()?;
        let writer = DataWriter::CreateDataWriter(&stream)?;
        writer.WriteBytes(data)?;
        writer.StoreAsync()?.join()?;
        writer.DetachStream()?;
        stream.Seek(0)?;
        let display = self.controls.DisplayUpdater()?;
        display.SetThumbnail(&RandomAccessStreamReference::CreateFromStream(&stream)?)?;
        self.art = Some(stream);
        display.Update()
    }
}
impl Drop for Session {
    fn drop(&mut self) {
        let _ = self.controls.RemoveButtonPressed(self.button);
        let _ = self
            .controls
            .RemovePlaybackPositionChangeRequested(self.seek);
        let _ = self.controls.SetIsEnabled(false);
    }
}
#[no_mangle]
pub extern "C" fn wm_media_start(hwnd: usize) -> bool {
    if unsafe { RoInitialize(RO_INIT_SINGLETHREADED) }.is_err() {
        return false;
    }
    match Session::new(hwnd) {
        Ok(session) => {
            SESSION.with(|s| s.replace(Some(session)));
            true
        }
        Err(_) => {
            unsafe { RoUninitialize() };
            false
        }
    }
}
#[no_mangle]
pub extern "C" fn wm_media_stop() {
    if SESSION.with(|s| s.take()).is_some() {
        unsafe { RoUninitialize() }
    }
}
#[no_mangle]
pub extern "C" fn wm_media_poll() -> i64 {
    EVENTS
        .lock()
        .ok()
        .and_then(|mut e| e.pop_front())
        .unwrap_or(-1)
}
#[no_mangle]
pub unsafe extern "C" fn wm_media_cover(ptr: *const u8, n: usize) {
    SESSION.with(|s| {
        if let Some(session) = s.borrow_mut().as_mut() {
            let _ = session.cover(std::slice::from_raw_parts(ptr, n));
        }
    });
}
pub fn update(arg: &str) {
    if let Ok(value) = serde_json::from_str(arg) {
        SESSION.with(|s| {
            if let Some(session) = s.borrow_mut().as_mut() {
                let _ = session.update(&value);
            }
        });
    }
}
