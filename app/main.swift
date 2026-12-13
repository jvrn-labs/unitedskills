import Cocoa
import WebKit

final class AppDelegate: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, NSWindowDelegate {
    var window: NSWindow!
    var web: WKWebView!
    var server: Process?
    let bg = NSColor(srgbRed: 0.078, green: 0.078, blue: 0.078, alpha: 1)

    func applicationDidFinishLaunching(_ n: Notification) {
        buildMenu()
        let cfg = WKWebViewConfiguration()
        web = WKWebView(frame: .zero, configuration: cfg)
        web.navigationDelegate = self; web.uiDelegate = self
        web.setValue(false, forKey: "drawsBackground")   // no white flash while loading

        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1360, height: 900),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable],
                          backing: .buffered, defer: false)
        window.title = "Untitled Skills"
        window.titlebarAppearsTransparent = true
        window.backgroundColor = bg
        window.minSize = NSSize(width: 720, height: 520)
        window.contentView = web
        window.delegate = self
        window.setFrameAutosaveName("UntitledSkillsMain")
        if !window.setFrameUsingName("UntitledSkillsMain") { window.center() }
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        startServer()
    }

    func startServer() {
        guard let res = Bundle.main.resourcePath else { return }
        let support = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("UntitledSkills").path
        let p = Process()
        p.executableURL = URL(fileURLWithPath: "/usr/bin/python3")
        p.arguments = [res + "/server/server.py", "0"]
        var env = ProcessInfo.processInfo.environment
        env["PATH"] = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"   // so `gh` is found for star counts
        env["UNTITLED_SKILLS_DATA"] = support
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        p.environment = env
        let pipe = Pipe(); p.standardOutput = pipe; p.standardError = FileHandle.nullDevice
        var buf = Data()
        pipe.fileHandleForReading.readabilityHandler = { [weak self] h in
            buf.append(h.availableData)
            guard let s = String(data: buf, encoding: .utf8),
                  let r = s.range(of: #"127\.0\.0\.1:(\d+)"#, options: .regularExpression) else { return }
            h.readabilityHandler = nil
            let port = s[r].split(separator: ":").last!
            DispatchQueue.main.async { self?.web.load(URLRequest(url: URL(string: "http://127.0.0.1:\(port)/")!)) }
        }
        p.terminationHandler = { [weak self] proc in
            if proc.terminationReason == .uncaughtSignal || proc.terminationStatus != 0 {
                DispatchQueue.main.async { self?.showError() }
            }
        }
        do { try p.run(); server = p } catch { showError() }
    }

    func showError() {
        web.loadHTMLString("<body style='background:#141414;color:#fff;font:16px -apple-system;display:grid;place-items:center;height:100vh;margin:0'><div>Couldn’t start the skills server (needs /usr/bin/python3).<br>Install Xcode Command Line Tools: <code>xcode-select --install</code></div></body>", baseURL: nil)
    }

    // Links to other sites (GitHub etc.) open in the default browser
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        if let u = a.request.url, u.host != "127.0.0.1", a.navigationType == .linkActivated {
            NSWorkspace.shared.open(u); decisionHandler(.cancel); return
        }
        decisionHandler(.allow)
    }
    func webView(_ w: WKWebView, createWebViewWith c: WKWebViewConfiguration, for a: WKNavigationAction, windowFeatures f: WKWindowFeatures) -> WKWebView? {
        if let u = a.request.url { NSWorkspace.shared.open(u) }
        return nil
    }

    func buildMenu() {
        let main = NSMenu()
        func item(_ title: String, _ sel: Selector?, _ key: String, _ mods: NSEvent.ModifierFlags = .command) -> NSMenuItem {
            let i = NSMenuItem(title: title, action: sel, keyEquivalent: key); i.keyEquivalentModifierMask = mods; return i
        }
        let app = NSMenuItem(); main.addItem(app); let am = NSMenu(); app.submenu = am
        am.addItem(item("About Untitled Skills", #selector(NSApplication.orderFrontStandardAboutPanel(_:)), ""))
        am.addItem(.separator())
        am.addItem(item("Hide Untitled Skills", #selector(NSApplication.hide(_:)), "h"))
        am.addItem(.separator())
        am.addItem(item("Quit Untitled Skills", #selector(NSApplication.terminate(_:)), "q"))
        let ed = NSMenuItem(); main.addItem(ed); let em = NSMenu(title: "Edit"); ed.submenu = em
        em.addItem(item("Undo", Selector(("undo:")), "z")); em.addItem(item("Redo", Selector(("redo:")), "z", [.command, .shift]))
        em.addItem(.separator())
        em.addItem(item("Cut", #selector(NSText.cut(_:)), "x")); em.addItem(item("Copy", #selector(NSText.copy(_:)), "c"))
        em.addItem(item("Paste", #selector(NSText.paste(_:)), "v")); em.addItem(item("Select All", #selector(NSText.selectAll(_:)), "a"))
        let vw = NSMenuItem(); main.addItem(vw); let vm = NSMenu(title: "View"); vw.submenu = vm
        let rl = item("Reload", #selector(reload), "r"); rl.target = self; vm.addItem(rl)
        let wn = NSMenuItem(); main.addItem(wn); let wm = NSMenu(title: "Window"); wn.submenu = wm
        wm.addItem(item("Minimize", #selector(NSWindow.performMiniaturize(_:)), "m"))
        wm.addItem(item("Close", #selector(NSWindow.performClose(_:)), "w"))
        NSApp.mainMenu = main; NSApp.windowsMenu = wm
    }
    @objc func reload() { web.reload() }

    func applicationShouldTerminateAfterLastWindowClosed(_ s: NSApplication) -> Bool { true }
    func applicationWillTerminate(_ n: Notification) { server?.terminationHandler = nil; server?.terminate() }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.setActivationPolicy(.regular)
app.run()
