public struct Counter {
    public private(set) var count = 0
    public init() {}
    public mutating func add() { count += 1 }
    public mutating func reset() { count = 0 }
}
