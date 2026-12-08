import SwiftUI

/// Over everything while the hub refuses this build (426, `AppUpdate` in Hub.swift).
struct UpdateScreen: View {
  @Environment(\.openURL) private var openURL

  var body: some View {
    VStack(spacing: 20) {
      Spacer()
      Text("Yao").font(.yo(96)).foregroundStyle(.white)
      Text("Update Yao").font(.yo(30)).foregroundStyle(.white)
      Text("This version of Yao no longer works. Update to keep sending Yaos.")
        .font(.body).foregroundStyle(.white.opacity(0.9)).multilineTextAlignment(.center)
      Spacer()
      // TestFlight until Yao is in the App Store. Yao Dev: push.sh.
      if !Hub.isDevApp, let link = URL(string: "https://testflight.apple.com/join/V3wa1DeX") {
        Button { openURL(link) } label: {
          Text("Update").font(.yo(22)).frame(maxWidth: .infinity)
        }
        .buttonStyle(.glass)
        .controlSize(.large)
      }
    }
    .padding(.horizontal, 32)
    .padding(.bottom, 24)
    .frame(maxWidth: .infinity, maxHeight: .infinity)
    .background(.amethyst)
  }
}
