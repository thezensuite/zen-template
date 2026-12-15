import XCTest
import StarterZenCore

final class CounterTests: XCTestCase {
    func testIncrementAndReset() {
        var counter = Counter()
        XCTAssertEqual(counter.count, 0)
        counter.add()
        XCTAssertEqual(counter.count, 1)
        counter.reset()
        XCTAssertEqual(counter.count, 0)
    }
}
