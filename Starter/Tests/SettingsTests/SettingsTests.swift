import ZenCompatibility
import SwiftUI
import XCTest
import ZenSystem
import ZenUI
import ZenSnapshots
@testable import StarterZenModule

final class SettingsTests: XCTestCase {
    func testPrimaryActionWorksWithoutAccessibility() {
        for major in [14, 15, 26, 27, 28] {
            XCTAssertEqual(ZenCapability.evaluate(on: ZenOSVersion(major), requiresAccessibility: false,
                                                  trusted: false), .available)
        }
    }

    @MainActor func testSettingsInBothAppearances() throws {
        let dir = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("References")
        let model = Model()
        let services = ZenServices(previewLogin: .off, trusted: false, updates: .unavailable)
        for tab in [ZenSection.primary, .system] {
            let view = ProductSettings(model: model, services: services, initial: tab)
            try ZenSnapshot.verify(view, name: tab.rawValue, directory: dir,
                                   record: ProcessInfo.processInfo.environment["ZEN_RECORD_SNAPSHOTS"] == "1")
        }
    }

    @MainActor func testNoAutomaticUpdaterWithoutCredentials() {
        let services = ZenServices()
        services.start()
        XCTAssertEqual(services.updates, .unavailable)
    }

    func testPlacementNearScreenEdges() {
        let screen = CGRect(x: -900, y: 10, width: 900, height: 700)
        for x: CGFloat in [-900, -450, 0] {
            let frame = Placement.panel(CGSize(width: 310, height: 120), anchor: x, area: screen)
            XCTAssertTrue(screen.contains(frame))
        }
    }
}
