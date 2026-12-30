import SwiftUI
import Capacitor
import UIKit
import WebKit

// Buffers PDFs handed to the app via the iOS share sheet / "Open with..."
// (e.g. a PDF received in WeChat) until the WebView JS runtime is ready.
final class IncomingPDF {
    static let shared = IncomingPDF()
    var pendingName: String?
    var pendingBase64: String?
    private var retries = 0

    func handle(_ url: URL) {
        guard url.isFileURL, url.pathExtension.lowercased() == "pdf" else { return }
        let scoped = url.startAccessingSecurityScopedResource()
        defer { if scoped { url.stopAccessingSecurityScopedResource() } }
        guard let data = try? Data(contentsOf: url), !data.isEmpty else { return }
        pendingName = url.lastPathComponent
        pendingBase64 = data.base64EncodedString()
        retries = 0
        DispatchQueue.main.async { self.flush() }
    }

    private func topWebView() -> WKWebView? {
        guard let scene = UIApplication.shared.connectedScenes
                .compactMap({ $0 as? UIWindowScene }).first,
              let root = scene.windows.first?.rootViewController else { return nil }
        return findWebView(in: root)
    }

    private func findWebView(in vc: UIViewController) -> WKWebView? {
        if let w = vc.view as? WKWebView { return w }
        for sub in vc.view.subviews where sub is WKWebView { return sub as? WKWebView }
        for child in vc.children { if let w = findWebView(in: child) { return w } }
        if let presented = vc.presentedViewController { return findWebView(in: presented) }
        return nil
    }

    private func jsQuote(_ s: String) -> String {
        return s.replacingOccurrences(of: "\\", with: "\\\\")
                .replacingOccurrences(of: "'", with: "\\'")
                .replacingOccurrences(of: "\n", with: "\\n")
                .replacingOccurrences(of: "\r", with: "\\r")
    }

    func flush() {
        guard let name = pendingName, let b64 = pendingBase64 else { return }
        guard let wv = topWebView() else { return schedule() }
        let js = "window.__fillablePdfOpenExternal && window.__fillablePdfOpenExternal('\(jsQuote(name))', '\(b64)')"
        wv.evaluateJavaScript(js) { result, _ in
            if let ok = result as? Bool, ok {
                self.pendingName = nil
                self.pendingBase64 = nil
                self.retries = 0
            } else {
                self.schedule()
            }
        }
    }

    private func schedule() {
        guard retries < 40 else { pendingName = nil; pendingBase64 = nil; return }
        retries += 1
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { self.flush() }
    }
}

@main
struct CapacitorApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) var appDelegate

    var body: some Scene {
        WindowGroup {
            CapacitorView()
                .ignoresSafeArea()
                .onOpenURL { url in
                    IncomingPDF.shared.handle(url)
                    SceneDelegateProxy.shared.handle(openURL: url)
                }
                .onContinueUserActivity(NSUserActivityTypeBrowsingWeb) { activity in
                    SceneDelegateProxy.shared.handle(userActivity: activity)
                }
        }
    }
}
