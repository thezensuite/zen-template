// swift-tools-version: 5.10
import PackageDescription

let package = Package(
    name: "StarterZen",
    platforms: [.macOS(.v14)],
    products: [.library(name: "StarterZenModule", targets: ["StarterZenModule"])],
    dependencies: [
        .package(url: "https://github.com/thezensuite/zen-kit.git", revision: "ecd4b0d5fe8db76eda55b4eb88c61ca8e301ee9b")
    ],
    targets: [
        .target(name: "StarterZenCore", path: "Sources/Core"),
        .target(
            name: "StarterZenModule",
            dependencies: [
                "StarterZenCore",
                .product(name: "ZenModule", package: "zen-kit"),
                .product(name: "ZenCompatibility", package: "zen-kit"),
                .product(name: "ZenSystem", package: "zen-kit"),
                .product(name: "ZenUI", package: "zen-kit")
            ],
            path: "Sources", exclude: ["Core", "Launcher"], sources: ["App", "Features", "Platform"]
        ),
        .executableTarget(
            name: "StarterZen",
            dependencies: ["StarterZenModule", .product(name: "ZenModule", package: "zen-kit")],
            path: "Sources/Launcher",
            linkerSettings: [.unsafeFlags(["-Xlinker", "-rpath", "-Xlinker", "@executable_path/../Frameworks"])]
        ),
        .testTarget(name: "StarterZenCoreTests", dependencies: ["StarterZenCore"], path: "Tests/CoreTests"),
        .testTarget(name: "SettingsTests", dependencies: [
            "StarterZenModule",
            .product(name: "ZenCompatibility", package: "zen-kit"),
            .product(name: "ZenModule", package: "zen-kit"),
            .product(name: "ZenSnapshots", package: "zen-kit"),
            .product(name: "ZenSystem", package: "zen-kit"),
            .product(name: "ZenUI", package: "zen-kit")
        ])
    ]
)
