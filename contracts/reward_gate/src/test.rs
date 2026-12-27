use super::*;
use soroban_sdk::Env;

#[test]
fn ping_increments() {
    let env = Env::default();
    let id = env.register(RewardGate, ());
    let c = RewardGateClient::new(&env, &id);
    assert_eq!(c.ping(&41), 42);
}
