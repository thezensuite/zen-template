import SwiftUI
import StarterZenCore
import ZenSystem
import ZenUI

final class Model: ObservableObject {
    @Published var counter = Counter()
    @Published var showCount: Bool {
        didSet { defaults?.set(showCount, forKey: "showCount") }
    }
    private let defaults: UserDefaults?

    init(defaults: UserDefaults? = nil) {
        self.defaults = defaults
        showCount = defaults?.object(forKey: "showCount") as? Bool ?? true
    }
}

struct PrimaryPanel: View {
    @ObservedObject var model: Model
    let settings: () -> Void

    var body: some View {
        VStack(spacing: 16) {
            HStack {
                Text("StarterZen").font(.headline)
                Spacer()
                ZenSettingsButton(action: settings)
            }
            HStack {
                if model.showCount { Text("\(model.counter.count)").font(.title2.monospacedDigit()) }
                Spacer()
                Button("Reset") { model.counter.reset() }.disabled(model.counter.count == 0)
                Button("Add One") { model.counter.add() }
            }
        }.padding(16).frame(width: 310).zenPanelStyle()
    }
}

@MainActor
struct ProductSettings: View {
    @ObservedObject var model: Model
    @ObservedObject var services: ZenServices
    var initial: ZenSection = .primary

    var body: some View {
        ZenSettings(tabs: ZenTabs("Actions"), services: services, height: 460, initial: initial) { _ in
            Form {
                Section("Counter") {
                    Toggle(isOn: $model.showCount) { Label("Show count", systemImage: "number") }
                }
            }
        } footer: {
            Label("Ready", systemImage: "checkmark.circle").foregroundStyle(.secondary)
        }
    }
}
