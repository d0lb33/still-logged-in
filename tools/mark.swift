// Original home screen mark. Generate with swift tools/mark.swift from the project root.
import CoreGraphics
import Foundation
import ImageIO

let n = 1024
func color(_ h: Int, _ a: CGFloat = 1) -> CGColor {
  CGColor(red: CGFloat((h >> 16) & 255) / 255, green: CGFloat((h >> 8) & 255) / 255, blue: CGFloat(h & 255) / 255, alpha: a)
}
let rgb = CGColorSpace(name: CGColorSpace.sRGB)!
func gradient(_ colors: [CGColor]) -> CGGradient {
  CGGradient(colorsSpace: rgb, colors: colors as CFArray, locations: nil)!
}
func render(launch: Bool) {
  let alpha: CGImageAlphaInfo = launch ? .premultipliedLast : .noneSkipLast
  let g = CGContext(data: nil, width: n,height: n,bitsPerComponent: 8,bytesPerRow: n*4,space:rgb,bitmapInfo: alpha.rawValue)!
  let center = CGPoint(x:512,y:510)
  func disk(_ radius:CGFloat, _ ink:CGColor, _ at:CGPoint = CGPoint(x:512,y:510)) {
    g.setFillColor(ink)
    g.fillEllipse(in:CGRect(x:at.x-radius,y:at.y-radius,width:2*radius,height:2*radius))
  }
  if !launch {
    g.drawRadialGradient(gradient([color(0x984331), color(0x4E2031), color(0x241222),color(0x0C0916)]),startCenter:center,startRadius:0,endCenter:center,endRadius:720,options:.drawsAfterEndLocation)
  }
  let eye=CGMutablePath()
  eye.move(to:CGPoint(x:94,y:510))
  eye.addCurve(to:CGPoint(x:930,y:510),control1:CGPoint(x:354,y:846),control2:CGPoint(x:670,y:846))
  eye.addCurve(to:CGPoint(x:94,y:510),control1:CGPoint(x:670,y:174),control2:CGPoint(x:354,y:174))
  eye.closeSubpath()
  g.saveGState()
  g.addPath(eye)
  g.clip()
  g.drawLinearGradient(gradient([color(0xE4402E),color(0xFFAB5B),color(0xFFF1BE),color(0xFFBC75),color(0xD64933)]),start:CGPoint(x:422,y:260),end:CGPoint(x:602,y:762),options:[.drawsAfterEndLocation,.drawsBeforeStartLocation])
  // Six vanes of a projector shutter around a deep, keyhole-shaped pupil.
  disk(218,color(0x180F1D))
  g.saveGState()
  g.translateBy(x:512, y:510)
  g.setLineWidth(22)
  for i in 0..<6 {
    g.rotate(by:.pi/3)
    g.setStrokeColor(color(i<3 ? 0xF99754 : 0xE85F35))
    g.beginPath()
    g.addArc(center:.zero,radius:162,startAngle:0.01,endAngle:0.79,clockwise:false)
    g.addLine(to:CGPoint(x:40,y:112))
    g.strokePath()
  }
  g.restoreGState()
  disk(66,color(0xFFF2D2),CGPoint(x:512,y:537))
  g.move(to:CGPoint(x:512,y:600));g.addLine(to:CGPoint(x:555,y:427))
  g.addLine(to:CGPoint(x:469,y:427));g.closePath();g.fillPath()
  g.restoreGState()
  let indicator = CGPoint(x:777,y:285)
  disk(71,color(0x170D1B),indicator)
  disk(48,color(0xE0F35A),indicator)
  let file = URL(fileURLWithPath:"assets/" + (launch ? "launch.png" : "app-icon.png"))
  let png = CGImageDestinationCreateWithURL(file as CFURL,"public.png" as CFString,1,nil)!
  CGImageDestinationAddImage(png,g.makeImage()!,nil)
  precondition(CGImageDestinationFinalize(png))
}
render(launch:false)
render(launch:true)
