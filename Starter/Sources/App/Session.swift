import ZenModule
import SwiftUI
import ZenUI
import ZenSystem

@MainActor
final class Controller: NSObject, ZenSession, NSWindowDelegate {
    private let model: Model
    private let context: ZenModuleContext
    private let panel = ZenPanel()
    private var status: NSStatusItem?
    private var window: NSWindow?
    private var monitor: Any?
    private let product = "StarterZen"

    init(context: ZenModuleContext) {
        self.context = context
        model = Model(defaults: context.defaults)
    }

    func start() {
        panel.delegate = self
        if context.standalone {
            let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
            status = item
            ZenStatusMenu.configure(item, product: product, fallback: "rectangle.split.2x1",
                                    target: self, action: #selector(clicked))
        }
        monitor = NSEvent.addLocalMonitorForEvents(matching: .keyDown) { [weak self] event in
            guard let self, self.panel.isKeyWindow else { return event }
            if event.keyCode == 53 { self.dismiss(); return nil }
            if ZenStatusMenu.isSettingsShortcut(event) { self.settings(); return nil }
            return event
        }
        if context.standalone && CommandLine.arguments.contains("--smoke") {
            // Run only on a dedicated test desktop.
            // Let AppKit enter termination outside a main-queue callback so
            // the delegate's async shutdown can drain on the main actor.
            perform(#selector(smokeTest), with: nil, afterDelay: 0)
        }
    }

    @objc private func smokeTest() {
        present()
        precondition(panel.isVisible)
        settings()
        precondition(!panel.isVisible && window?.isVisible == true)
        window?.close()
        NSApp.terminate(nil)
    }

    func stop() async {
        if let monitor { NSEvent.removeMonitor(monitor) }
        monitor = nil
        dismiss()
        panel.delegate = nil
        panel.contentView = nil
        window?.close()
        window = nil
        if let status { NSStatusBar.system.removeStatusItem(status) }
        status = nil
    }

    func presentFeature() { present() }

    func settingsView() -> AnyView {
        context.settings(ProductSettings(model: model, services: context.services))
    }

    @objc func clicked() {
        guard let status else { return }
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
        let anchor = status?.button?.window
        guard let screen = anchor?.screen ?? NSScreen.main else { return }
        let host = NSHostingView(rootView: PrimaryPanel(model: model, settings: { [weak self] in self?.settings() }))
        panel.contentView = host
        panel.setFrame(Placement.panel(host.fittingSize, anchor: anchor?.frame.midX ?? screen.visibleFrame.midX,
                                       area: screen.visibleFrame), display: true)
        panel.makeKeyAndOrderFront(nil)
        status?.button?.highlight(true)
    }

    private func dismiss() {
        panel.orderOut(nil)
        status?.button?.highlight(false)
    }

    func windowDidResignKey(_ notification: Notification) {
        if panel.isVisible { dismiss() }
    }

    @objc func settings() {
        dismiss()
        if let request = context.requestSettings { request(); return }
        window?.close()
        let next = ZenSettingsWindow.make(product: product) { settingsView() }
        window = next
        ZenSettingsWindow.show(next)
    }
}
