#include "window.h"
#include "tooltips.h"
#include <windows.h>
#include <shobjidl.h>

// Refresh non-client metrics before Qt applies the new scale (QTBUG-142163).
bool Window::event(QEvent *e) {
    if (e->type() == QEvent::DevicePixelRatioChange && frameRatio != devicePixelRatioF()) {
        frameRatio = devicePixelRatioF();
        if (windowHandle() && QGuiApplication::platformName() == "windows")
            SetWindowPos(reinterpret_cast<HWND>(winId()), nullptr, 0, 0, 0, 0,
                         SWP_FRAMECHANGED | SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE |
                         SWP_NOZORDER | SWP_NOOWNERZORDER);
    }
    return QMainWindow::event(e);
}

#ifdef WM_QA
#include "../tests/test.h"
extern "C" __declspec(dllexport) int wm_test(const char *dir, int full) {
    int argc = 1;
    char name[] = "WMplayer";
    char *argv[] = {name, nullptr};
    root = Str::fromUtf8(dir);
    config = root + "/MusicPlayer";
#else
int main(int argc, char **argv) {
    config = QDir::fromNativeSeparators(qEnvironmentVariable("APPDATA")) + "/MusicPlayer";
#endif
    SetCurrentProcessExplicitAppUserModelID(L"WMplayer.WMplayer");
    QApplication app(argc, argv);
    HoverTips tips;
    app.setApplicationName("WMplayer");
    app.setOrganizationName("WMplayer");
#ifndef WM_QA
    root = app.applicationDirPath();
#endif
    app.setWindowIcon(QIcon(root + "/assets/wmplayer.ico"));
    Window window;
#ifdef WM_QA
    if (!qEnvironmentVariableIsSet("WM_TEST_VISIBLE")) {
        window.setAttribute(Qt::WA_DontShowOnScreen);
    }
    window.show();
    app.processEvents();
    window.grab();
    return exercise(window, full);
#else
    window.show();
    return app.exec();
#endif
}
