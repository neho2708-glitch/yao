//! Yao's client core: Yao over Oy. The engine (identities, sessions, delivery, groups, storage, media) is Oy's client
//! core, `oy_client`, the same for every app on Oy; what a Yao is (YoIP – Yao over OyIP, core/SPEC.md) is `content`.
//! One implementation for iOS, Android, the CLI and the services.
//!
//! The names of before stay: `Client`, `Event`, `Message`, `state::State`, … are oy-client's with Yao's content.

pub mod connect;
pub mod content;

pub use connect::Connections;
pub use content::{Content, Media};
pub use oy_client::*;

/// Oy's client with Yao's content.
pub type Client = oy_client::Client<Content>;
/// What happened, for the app to show.
pub type Event = oy_client::Event<Content>;
/// A message between Yao devices.
pub type Message = oy_client::Message<Content>;
/// The outcome of a delivery step (`Client::send_end`).
pub type Sent = oy_client::Sent<Content>;
#[cfg(feature = "test-support")]
pub type Saved = oy_client::Saved<Content>;
#[cfg(feature = "test-support")]
pub type Memory = oy_client::Memory<Content>;

/// The state of a Yao client (oy-client's, with Yao's content in its events).
pub mod state {
    pub use oy_client::state::*;
    pub type State = oy_client::state::State<crate::Content>;
}

/// The state shared by an app and its extensions.
pub mod statedb {
    pub use oy_client::statedb::*;
    pub type Loaded = oy_client::statedb::Loaded<crate::Content>;
}

/// What only Yao calls a client to do.
pub trait SendYo {
    /// A Yao (with nothing) to a contact.
    fn send_yo(&mut self, to: &str) -> Result<Vec<Event>>;
    /// Answers a Yao just received by sync, before its deferred maintenance. No inbox fetch.
    fn echo_yo(&mut self, user: &str) -> Result<Vec<Event>>;
}

impl SendYo for Client {
    fn send_yo(&mut self, to: &str) -> Result<Vec<Event>> {
        self.send_ping(to)
    }

    fn echo_yo(&mut self, user: &str) -> Result<Vec<Event>> {
        self.echo_ping(user)
    }
}
