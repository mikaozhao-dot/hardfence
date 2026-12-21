import Cocoa
import WebKit

final class Dashboard: NSObject, NSApplicationDelegate, WKScriptMessageHandlerWithReply,
  WKNavigationDelegate
{
  var window: NSWindow!
  var web: WKWebView!
  let files = Bundle.main.resourceURL!.appendingPathComponent("app")
  let check = CommandLine.arguments.contains("--check-ui")
  let chinese =
    CommandLine.arguments.contains("--zh")
    || (!CommandLine.arguments.contains("--en")
      && Locale.preferredLanguages.first?.hasPrefix("zh") == true)
  let io = DispatchQueue(label: "dev.hardfence.dashboard")
  func applicationDidFinishLaunching(_ note: Notification) {
    let menu = NSMenu()
    let item = menu.addItem(withTitle: "Hardfence", action: nil, keyEquivalent: "")
    let commands = NSMenu()
    commands.addItem(
      withTitle: chinese ? "关闭窗口" : "Close Window", action: #selector(NSWindow.performClose(_:)),
      keyEquivalent: "w")
    commands.addItem(
      withTitle: chinese ? "退出 Hardfence" : "Quit Hardfence",
      action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
    item.submenu = commands
    NSApp.mainMenu = menu
    let config = WKWebViewConfiguration()
    config.websiteDataStore = .nonPersistent()
    config.userContentController.addScriptMessageHandler(
      self, contentWorld: .page, name: "hardfence")
    let area = NSScreen.screens.first?.visibleFrame.size ?? NSSize(width: 1280, height: 900)
    let rect = NSRect(
      x: 0, y: 0, width: check ? 1220 : min(1240, area.width - 40),
      height: check ? 970 : min(960, area.height - 70))
    window = NSWindow(
      contentRect: rect, styleMask: [.titled, .resizable, .closable, .miniaturizable],
      backing: .buffered, defer: false)
    window.title = "Hardfence   ·   1.2.0"
    window.appearance = NSAppearance(named: .darkAqua)
    window.minSize = NSSize(width: 740, height: 520)
    window.isReleasedWhenClosed = false
    web = WKWebView(frame: rect, configuration: config)
    web.navigationDelegate = self
    window.contentView = web
    window.center()
    let assets = files.appendingPathComponent("dashboard/static")
    web.loadFileURL(
      assets.appendingPathComponent(chinese ? "zh.html" : "en.html"), allowingReadAccessTo: assets)
    if !check {
      showOnPrimaryDisplay()
    } else {
      DispatchQueue.main.asyncAfter(deadline: .now() + 18) { exit(3) }
    }
  }
  func showOnPrimaryDisplay() {
    guard let screen = NSScreen.screens.first else {
      window.makeKeyAndOrderFront(nil)
      return
    }
    if window.isMiniaturized { window.deminiaturize(nil) }
    if !window.styleMask.contains(.fullScreen) {
      let area = screen.visibleFrame.insetBy(dx: 20, dy: 20)
      let width = min(window.frame.width, area.width)
      let height = min(window.frame.height, area.height)
      window.setFrame(
        NSRect(x: area.midX - width / 2, y: area.midY - height / 2, width: width, height: height),
        display: true)
    }
    window.collectionBehavior.insert(.moveToActiveSpace)
    window.makeKeyAndOrderFront(nil)
  }
  func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool
  {
    showOnPrimaryDisplay()
    return false
  }
  func webView(
    _ view: WKWebView, decidePolicyFor action: WKNavigationAction,
    decisionHandler: @escaping (WKNavigationActionPolicy) -> Void
  ) {
    decisionHandler(action.request.url?.isFileURL == true ? .allow : .cancel)
  }
  func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
  func userContentController(
    _ controller: WKUserContentController, didReceive message: WKScriptMessage,
    replyHandler: @escaping (Any?, String?) -> Void
  ) {
    guard message.frameInfo.isMainFrame, message.frameInfo.request.url?.isFileURL == true,
      let mode = message.body as? String
    else {
      replyHandler(nil, "invalid")
      return
    }
    if mode == "quit" {
      replyHandler([:], nil)
      NSApp.terminate(nil)
      return
    }
    let parts = mode.components(separatedBy: ":")
    guard parts.count == 2, ["real", "sample", "real-full", "sample-full"].contains(parts[0]),
      ["zh", "en"].contains(parts[1])
    else {
      replyHandler(nil, "invalid")
      return
    }
    let request = check ? "sample" : parts[0]
    let file = files.appendingPathComponent("dashboard/desktop.py")
    io.async {
      let task = Process()
      let pipe = Pipe()
      let roots = [
        "/opt/homebrew/bin/", "/usr/local/bin/",
        "/Library/Frameworks/Python.framework/Versions/Current/bin/",
      ]
      let names = ["python3.15", "python3.14", "python3.13", "python3.12", "python3.11", "python3"]
      guard
        let executable = roots.flatMap({ root in names.map { root + $0 } }).first(where: {
          FileManager.default.isExecutableFile(atPath: $0)
        })
      else {
        DispatchQueue.main.async { replyHandler(nil, "Python 3.11+ required") }
        return
      }
      task.executableURL = URL(fileURLWithPath: executable)
      task.arguments = ["-I", "-B", file.path, request, parts[1]]
      task.environment = [
        "HOME": NSHomeDirectory(), "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8",
      ]
      task.standardOutput = pipe
      task.standardError = FileHandle.nullDevice
      do {
        try task.run()
        let bytes = pipe.fileHandleForReading.readDataToEndOfFile()
        task.waitUntilExit()
        let data = try JSONSerialization.jsonObject(with: bytes)
        DispatchQueue.main.async { replyHandler(data, nil) }
      } catch { DispatchQueue.main.async { replyHandler(nil, "读取失败") } }
    }
  }
  func webView(_ view: WKWebView, didFinish nav: WKNavigation!) {
    guard check else { return }
    DispatchQueue.main.asyncAfter(deadline: .now() + 2.0) {
      view.evaluateJavaScript(
        "document.querySelectorAll('#engines article').length===5 && document.querySelectorAll('#trendTable tbody tr').length===30 && !document.querySelector('#content').hidden && !document.querySelector('#sampleBanner').hidden"
      ) { result, _ in
        guard result as? Bool == true else { exit(4) }
        view.takeSnapshot(with: nil) { image, _ in
          guard let t = image?.tiffRepresentation,
            let png = NSBitmapImageRep(data: t)?.representation(using: .png, properties: [:])
          else { exit(5) }
          let filename = self.chinese ? "dashboard-zh.png" : "dashboard-en.png"
          do { try png.write(to: URL(fileURLWithPath: filename), options: .atomic) } catch {
            exit(6)
          }
          exit(0)
        }
      }
    }
  }
}
let app = NSApplication.shared
let delegate = Dashboard()
app.setActivationPolicy(delegate.check ? .prohibited : .regular)
app.delegate = delegate
app.run()
