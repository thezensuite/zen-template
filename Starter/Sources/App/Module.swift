import Foundation
import ZenModule
import ZenSystem

@MainActor
public struct StarterZenModule: ZenModule {
    public let id = "com.thezensuite.StarterZen"
    public let name = "StarterZen"

    public init() {}

    public func makeSession(in context: ZenModuleContext) -> any ZenSession {
        Controller(context: context)
    }
}
