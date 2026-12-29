// Tells whether the current network is free or metered: prints "libera" or "a consumo". Usage: rete
import Network
import Foundation
let m = NWPathMonitor(); let s = DispatchSemaphore(value: 0)
m.pathUpdateHandler = { p in
    print(p.status != .satisfied ? "assente" : (p.isExpensive || p.isConstrained) ? "a consumo" : "libera"); s.signal() }
m.start(queue: DispatchQueue(label: "rete")); if s.wait(timeout: .now() + 5) == .timedOut { print("assente") }
