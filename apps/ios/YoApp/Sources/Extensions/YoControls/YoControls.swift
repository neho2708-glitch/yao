// Controls (Control Center, Lock Screen, Action button), widgets and the Live Activity; intents in YoIntents.swift.
// The controls' Yao symbols (yo.wordmark, yo.back, yo.letter) are custom SF Symbols in Resources/Symbols.xcassets
// (dev/symbols/make_symbols.py), compiled into this extension by dev/actool.sh.
import AppIntents
import Foundation
import SwiftUI
import WidgetKit

// @main: NSExtensionMain (ITMS-90898) finds the bundle through the __swift5_entry section @main writes (ITMS-90896).
@main
struct YoControls: WidgetBundle {
  var body: some Widget {
    SendYoControl()
    YoBackControl()
    YoCameraControl()
    OpenYoControl()
    YoFriendWidget()
    YoListWidget()
    YoBackWidget()
    YoOpenWidget()
    YoCameraWidget()
    YoSentLiveActivity()
  }
}

struct SendYoConfiguration: ControlConfigurationIntent {
  static let title: LocalizedStringResource = "Send Yao"
  static let isDiscoverable = false

  @Parameter(title: "Friend")
  var friend: FriendEntity?

  init() {}

  func perform() async throws -> some IntentResult { .result() }
}

struct SendYoControl: ControlWidget {
  var body: some ControlWidgetConfiguration {
    AppIntentControlConfiguration(kind: "io.github.neho2708glitch.yao.ios.controls.send", provider: Provider()) { friend in
      // Without a friend (its configuration skipped) the intent opens Yao, where a tap on a name sends the Yao.
      ControlWidgetButton(action: friend.map(SendYoNowIntent.init(friend:)) ?? SendYoNowIntent()) {
        Label(friend.map { "Yao \($0.title)" } ?? "Send Yao", image: "yo.wordmark")
          .controlWidgetActionHint(friend.map { "Yao \($0.title)" } ?? "Open Yao")
      }
    }
    .displayName("Send Yao")
    .description("Sends one Yao to a friend or group.")
    .promptsForUserConfiguration()
  }

  struct Provider: AppIntentControlValueProvider {
    func previewValue(configuration: SendYoConfiguration) -> FriendEntity? { configuration.friend }
    func currentValue(configuration: SendYoConfiguration) async throws -> FriendEntity? { configuration.friend }
  }
}

/// Names whom it Yaos ("Yao Sora", so iOS hints "Hold to Yao Sora"); "Yao Back" until someone Yao'd you. ShareBridge reloads
/// it with the Lock Screen widgets on a new Yao.
struct YoBackControl: ControlWidget {
  static let kind = ShareBridge.yoBackControlKind

  var body: some ControlWidgetConfiguration {
    StaticControlConfiguration(kind: Self.kind, provider: Provider()) { name in
      ControlWidgetButton(action: YoBackNowIntent()) {
        if let name {
          Label("Yao \(name)", image: "yo.back")
        } else {
          Label("Yao Back", image: "yo.back")
        }
      }
    }
    .displayName("Yao Back")
    .description("Sends a Yao back to whoever sent you the last one.")
  }

  struct Provider: ControlValueProvider {
    var previewValue: String? { nil }
    func currentValue() async throws -> String? { YoEntry.lastSender() }
  }
}

struct YoCameraControl: ControlWidget {
  var body: some ControlWidgetConfiguration {
    StaticControlConfiguration(kind: "io.github.neho2708glitch.yao.ios.controls.camera") {
      ControlWidgetButton(action: YoCameraIntent()) {
        Label("Yao Camera", systemImage: "camera.fill")
      }
    }
    .displayName("Yao Camera")
    .description("Opens Yao in the camera.")
  }
}

struct OpenYoControl: ControlWidget {
  var body: some ControlWidgetConfiguration {
    StaticControlConfiguration(kind: "io.github.neho2708glitch.yao.ios.controls.open") {
      ControlWidgetButton(action: OpenYoIntent()) {
        Label("Open Yao", image: "yo.letter")
      }
    }
    .displayName("Open Yao")
    .description("Opens Yao.")
  }
}
