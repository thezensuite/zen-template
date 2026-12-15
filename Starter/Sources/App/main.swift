import SwiftUI
import ZenUI
import ZenSystem

@MainActor
final class Controller: NSObject, NSApplicationDelegate, NSWindowDelegate {
    let model = Model(defaults: .standard)
    let services = ZenServices()
    let panel = ZenPanel()
    private let status = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
    private var window: NSWindow?
    private var monitor: Any?
    private let product = "StarterZen"

    func applicationDidFinishLaunching(_ notification: Notification) {
        services.start()
        panel.delegate = self
        ZenStatusMenu.configure(status, product: product, fallback: "rectangle.split.2x1",
                                target: self, action: #selector(clicked))
        monitor = NSEvent.addLocalMonitorForEvents(matching: .keyDown) { [weak self] event in
            guard let self, self.panel.isKeyWindow else { return event }
            if event.keyCode == 53 { self.dismiss(); return nil }
            if ZenStatusMenu.isSettingsShortcut(event) { self.settings(); return nil }
            return event
        }
        if CommandLine.arguments.contains("--smoke") {
            // Run only on a dedicated test desktop.
            DispatchQueue.main.async {
                self.present()
                precondition(self.panel.isVisible)
                self.settings()
                precondition(!self.panel.isVisible && self.window?.isVisible == true)
                self.window?.close()
                NSApp.terminate(nil)
            }
        }
    }

    @objc func clicked() {
        if ZenStatusMenu.isSecondaryClick(NSApp.currentEvent) {
            dismiss()
            let menu = NSMenu()
            ZenStatusMenu.append(to: menu, product: product, target: self, settings: #selector(settings))
            ZenStatusMenu.present(menu, on: status)
        } else if panel.isVisible {
            dismiss()
        } else {
            present()
        }
    }

    private func present() {
        guard let anchor = status.button?.window,
              let screen = anchor.screen ?? NSScreen.main else { return }
        let host = NSHostingView(rootView: PrimaryPanel(model: model, settings: { [weak self] in self?.settings() }))
        panel.contentView = host
        panel.setFrame(Placement.panel(host.fittingSize, anchor: anchor.frame.midX,
                                       area: screen.visibleFrame), display: true)
        panel.makeKeyAndOrderFront(nil)
        status.button?.highlight(true)
    }

    private func dismiss() {
        panel.orderOut(nil)
        status.button?.highlight(false)
    }

    func windowDidResignKey(_ notification: Notification) {
        if panel.isVisible { dismiss() }
    }

    @objc func settings() {
        dismiss()
        window?.close()
        let next = ZenSettingsWindow.make(product: product) { ProductSettings(model: model, services: services) }
        window = next
        ZenSettingsWindow.show(next)
    }
}

MainActor.assumeIsolated {
    let app = NSApplication.shared
    let controller = Controller()
    app.setActivationPolicy(.accessory)
    app.delegate = controller
    withExtendedLifetime(controller) { app.run() }
}
