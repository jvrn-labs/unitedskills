import Cocoa
let size: CGFloat = 1024
let img = NSImage(size: NSSize(width: size, height: size))
img.lockFocus()
let rect = NSRect(x: 100, y: 100, width: 824, height: 824)
let path = NSBezierPath(roundedRect: rect, xRadius: 185, yRadius: 185)
NSGradient(colors: [NSColor(srgbRed: 0.17, green: 0.17, blue: 0.17, alpha: 1), NSColor(srgbRed: 0.07, green: 0.07, blue: 0.07, alpha: 1)])!.draw(in: path, angle: -90)
NSColor(white: 1, alpha: 0.10).setStroke(); path.lineWidth = 4; path.stroke()
let style = NSMutableParagraphStyle(); style.alignment = .center
let attrs: [NSAttributedString.Key: Any] = [.font: NSFont.systemFont(ofSize: 560, weight: .bold), .foregroundColor: NSColor.white, .paragraphStyle: style, .kern: -20]
("U" as NSString).draw(in: NSRect(x: 100, y: 190, width: 824, height: 660), withAttributes: attrs)
// small star accent
let star = NSBezierPath(); let c = CGPoint(x: 700, y: 700); let R: CGFloat = 70, r: CGFloat = 30
for i in 0..<10 { let a = CGFloat(i) * .pi / 5 + .pi / 2; let rad = i % 2 == 0 ? R : r
  let p = CGPoint(x: c.x + cos(a) * rad, y: c.y + sin(a) * rad); i == 0 ? star.move(to: p) : star.line(to: p) }
star.close(); NSColor(srgbRed: 0.96, green: 0.77, blue: 0.32, alpha: 1).setFill(); star.fill()
img.unlockFocus()
let rep = NSBitmapImageRep(data: img.tiffRepresentation!)!
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: CommandLine.arguments[1]))
