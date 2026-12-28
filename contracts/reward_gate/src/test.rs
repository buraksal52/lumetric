use super::*;
use soroban_sdk::IntoVal;
use soroban_sdk::{
    testutils::{Address as _, Ledger},
    token::{Client as TokenClient, StellarAssetClient},
    Address, BytesN, Env, String, Symbol,
};

pub struct Setup<'a> {
    pub env: Env,
    pub c: RewardGateClient<'a>,
    pub token: Address,
    pub creator: Address,
    pub target: Address,
    pub beneficiary: Address,
    pub attestor: Address,
}

pub const REWARD: i128 = 1_000;
pub const START: u64 = 1_000;
pub const END: u64 = 2_000;
pub const DEADLINE: u64 = 3_000;

pub fn setup<'a>() -> Setup<'a> {
    let env = Env::default();
    env.mock_all_auths();
    env.ledger().set_timestamp(500);
    let id = env.register(RewardGate, ());
    let c = RewardGateClient::new(&env, &id);
    let admin = Address::generate(&env);
    let token = env.register_stellar_asset_contract_v2(admin).address();
    let creator = Address::generate(&env);
    StellarAssetClient::new(&env, &token).mint(&creator, &10_000);
    Setup {
        c,
        token,
        creator,
        target: Address::generate(&env),
        beneficiary: Address::generate(&env),
        attestor: Address::generate(&env),
        env,
    }
}

pub fn policy(env: &Env) -> BytesN<32> {
    BytesN::from_array(env, &[7u8; 32])
}

impl<'a> Setup<'a> {
    pub fn create(&self, id: u64) -> Result<(), Error> {
        self.try_create(id, REWARD, START, END, DEADLINE)
    }
    pub fn try_create(&self, id: u64, reward: i128, s: u64, e: u64, d: u64) -> Result<(), Error> {
        match self.c.try_create_campaign(
            &id,
            &self.creator,
            &self.target,
            &self.beneficiary,
            &self.token,
            &reward,
            &s,
            &e,
            &d,
            &self.attestor,
            &policy(&self.env),
            &String::from_str(&self.env, "controlled_target@0.1.0"),
            &Symbol::new(&self.env, "XLM_STROOPS"),
        ) {
            Ok(Ok(())) => Ok(()),
            Err(Ok(e)) => Err(e),
            other => panic!("unexpected result: {:?}", other),
        }
    }
    pub fn bal(&self, a: &Address) -> i128 {
        TokenClient::new(&self.env, &self.token).balance(a)
    }
}

#[test]
fn ping_increments() {
    let s = setup();
    assert_eq!(s.c.ping(&41), 42);
}

#[test]
fn create_fixes_terms_and_deposits_reward() {
    let s = setup();
    s.create(1).unwrap();
    let camp = s.c.get_campaign(&1);
    assert_eq!(camp.target, s.target);
    assert_eq!(camp.beneficiary, s.beneficiary);
    assert_eq!(camp.token, s.token);
    assert_eq!((camp.period_start, camp.period_end, camp.claim_deadline), (START, END, DEADLINE));
    assert_eq!(camp.reward, REWARD);
    assert_eq!(camp.attestor, s.attestor);
    assert_eq!(s.bal(&s.creator), 10_000 - REWARD);
    assert_eq!(s.bal(&s.c.address), REWARD);
}

#[test]
fn duplicate_id_rejected_and_no_second_deposit() {
    let s = setup();
    s.create(1).unwrap();
    assert_eq!(s.create(1), Err(Error::CampaignExists));
    assert_eq!(s.bal(&s.c.address), REWARD);
}

#[test]
fn invalid_parameters_rejected() {
    let s = setup();
    assert_eq!(s.try_create(1, 0, START, END, DEADLINE), Err(Error::InvalidParams));
    assert_eq!(s.try_create(1, -5, START, END, DEADLINE), Err(Error::InvalidParams));
    assert_eq!(s.try_create(1, REWARD, END, START, DEADLINE), Err(Error::InvalidParams));
    assert_eq!(s.try_create(1, REWARD, START, START, DEADLINE), Err(Error::InvalidParams));
    assert_eq!(s.try_create(1, REWARD, START, END, END), Err(Error::InvalidParams));
    // deadline already in the past
    s.env.ledger().set_timestamp(5_000);
    assert_eq!(s.try_create(1, REWARD, START, END, DEADLINE), Err(Error::InvalidParams));
    assert_eq!(s.bal(&s.c.address), 0);
}

#[test]
fn unknown_campaign_not_found() {
    let s = setup();
    assert!(matches!(s.c.try_get_campaign(&99), Err(Ok(Error::CampaignNotFound))));
}

#[test]
fn creator_authorization_is_required() {
    let env = Env::default();
    env.ledger().set_timestamp(500);
    let id = env.register(RewardGate, ());
    let c = RewardGateClient::new(&env, &id);
    let a = Address::generate(&env);
    let tok = env.register_stellar_asset_contract_v2(a.clone()).address();
    // no mock_all_auths: authorization must fail
    let r = c.try_create_campaign(
        &1, &a, &a, &a, &tok, &10, &START, &END, &DEADLINE, &a,
        &BytesN::from_array(&env, &[0u8; 32]),
        &String::from_str(&env, "m"),
        &Symbol::new(&env, "U"),
    );
    assert!(r.is_err());
}

// ---- CONTRACT-02: attestation and claim ----
use soroban_sdk::testutils::MockAuth;

fn att(s: &Setup, id: u64, cost: i128, expires: u64) -> Attestation {
    Attestation {
        campaign_id: id,
        target: s.target.clone(),
        period_start: START,
        period_end: END,
        model_version: String::from_str(&s.env, "controlled_target@0.1.0"),
        policy_hash: policy(&s.env),
        cost,
        unit: Symbol::new(&s.env, "XLM_STROOPS"),
        evidence_hash: BytesN::from_array(&s.env, &[9u8; 32]),
        expires_at: expires,
    }
}

fn try_attest(s: &Setup, a: &Attestation) -> Result<(), Error> {
    match s.c.try_attest(a) {
        Ok(Ok(())) => Ok(()),
        Err(Ok(e)) => Err(e),
        other => panic!("unexpected: {:?}", other),
    }
}

fn try_claim(s: &Setup, id: u64) -> Result<(), Error> {
    match s.c.try_claim(&id) {
        Ok(Ok(())) => Ok(()),
        Err(Ok(e)) => Err(e),
        other => panic!("unexpected: {:?}", other),
    }
}

fn after_period(s: &Setup) {
    s.env.ledger().set_timestamp(2_500);
}

#[test]
fn attest_then_claim_pays_beneficiary_once() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    let a = att(&s, 1, 5_000, 2_900);
    try_attest(&s, &a).unwrap();
    assert_eq!(s.c.get_attestation(&1), a);
    try_claim(&s, 1).unwrap();
    assert_eq!(s.bal(&s.beneficiary), REWARD);
    assert_eq!(s.bal(&s.c.address), 0);
    assert_eq!(s.c.get_campaign(&1).status, Status::Claimed);
}

#[test]
fn claim_at_equal_cost_is_allowed() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    try_attest(&s, &att(&s, 1, REWARD, 2_900)).unwrap();
    try_claim(&s, 1).unwrap();
}

#[test]
fn duplicate_claim_rejected_no_second_payment() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    try_attest(&s, &att(&s, 1, 5_000, 2_900)).unwrap();
    try_claim(&s, 1).unwrap();
    assert_eq!(try_claim(&s, 1), Err(Error::NotFunded));
    assert_eq!(s.bal(&s.beneficiary), REWARD);
}

#[test]
fn duplicate_attestation_rejected() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    try_attest(&s, &att(&s, 1, 5_000, 2_900)).unwrap();
    assert_eq!(try_attest(&s, &att(&s, 1, 9_999, 2_900)), Err(Error::AlreadyAttested));
    assert_eq!(s.c.get_attestation(&1).cost, 5_000);
}

#[test]
fn claim_without_attestation_rejected() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    assert_eq!(try_claim(&s, 1), Err(Error::NotAttested));
    assert_eq!(s.bal(&s.beneficiary), 0);
}

#[test]
fn policy_rejects_reward_above_cost() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    try_attest(&s, &att(&s, 1, REWARD - 1, 2_900)).unwrap();
    assert_eq!(try_claim(&s, 1), Err(Error::PolicyRejected));
    assert_eq!(s.bal(&s.c.address), REWARD);
}

#[test]
fn mismatched_attestations_rejected() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    let mut a = att(&s, 1, 5_000, 2_900);
    a.target = Address::generate(&s.env);
    assert_eq!(try_attest(&s, &a), Err(Error::Mismatch));
    let mut a = att(&s, 1, 5_000, 2_900);
    a.period_start += 1;
    assert_eq!(try_attest(&s, &a), Err(Error::Mismatch));
    let mut a = att(&s, 1, 5_000, 2_900);
    a.period_end += 1;
    assert_eq!(try_attest(&s, &a), Err(Error::Mismatch));
    let mut a = att(&s, 1, 5_000, 2_900);
    a.policy_hash = BytesN::from_array(&s.env, &[1u8; 32]);
    assert_eq!(try_attest(&s, &a), Err(Error::Mismatch));
    let mut a = att(&s, 1, 5_000, 2_900);
    a.model_version = String::from_str(&s.env, "other@9");
    assert_eq!(try_attest(&s, &a), Err(Error::Mismatch));
    let mut a = att(&s, 1, 5_000, 2_900);
    a.unit = Symbol::new(&s.env, "USD");
    assert_eq!(try_attest(&s, &a), Err(Error::Mismatch));
    // unknown campaign
    assert_eq!(try_attest(&s, &att(&s, 77, 5_000, 2_900)), Err(Error::CampaignNotFound));
    // nothing was stored by any rejected call
    assert!(matches!(s.c.try_get_attestation(&1), Err(Ok(Error::NotAttested))));
}

#[test]
fn negative_cost_and_early_attestation_rejected() {
    let s = setup();
    s.create(1).unwrap();
    // period not ended (now=500)
    assert_eq!(try_attest(&s, &att(&s, 1, 5_000, 2_900)), Err(Error::PeriodNotEnded));
    after_period(&s);
    assert_eq!(try_attest(&s, &att(&s, 1, -1, 2_900)), Err(Error::InvalidParams));
}

#[test]
fn expired_attestation_rejected_at_attest_and_claim() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    // already expired when submitted
    assert_eq!(try_attest(&s, &att(&s, 1, 5_000, 2_500)), Err(Error::Expired));
    // valid when submitted, expired when claimed
    try_attest(&s, &att(&s, 1, 5_000, 2_600)).unwrap();
    s.env.ledger().set_timestamp(2_600);
    assert_eq!(try_claim(&s, 1), Err(Error::Expired));
    assert_eq!(s.bal(&s.beneficiary), 0);
}

#[test]
fn claim_after_deadline_rejected() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    try_attest(&s, &att(&s, 1, 5_000, 9_000)).unwrap();
    s.env.ledger().set_timestamp(DEADLINE + 1);
    assert_eq!(try_claim(&s, 1), Err(Error::Expired));
    // and no new attestation after the deadline either
    let s2 = setup();
    s2.create(1).unwrap();
    s2.env.ledger().set_timestamp(DEADLINE + 1);
    assert_eq!(try_attest(&s2, &att(&s2, 1, 5_000, 9_000)), Err(Error::Expired));
}

#[test]
fn only_the_campaign_attestor_must_authorize_attest() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    try_attest(&s, &att(&s, 1, 5_000, 2_900)).unwrap();
    // the contract asked the campaign's attestor (not a caller-chosen address) to authorize
    let auths = s.env.auths();
    assert_eq!(auths.len(), 1);
    assert_eq!(auths[0].0, s.attestor);
}

#[test]
fn attest_without_attestor_authorization_fails() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    let stranger = Address::generate(&s.env);
    let a = att(&s, 1, 5_000, 2_900);
    // only `stranger` authorizes; the campaign attestor does not
    s.env.mock_auths(&[MockAuth {
        address: &stranger,
        invoke: &soroban_sdk::testutils::MockAuthInvoke {
            contract: &s.c.address,
            fn_name: "attest",
            args: (a.clone(),).into_val(&s.env),
            sub_invokes: &[],
        },
    }]);
    assert!(s.c.try_attest(&a).is_err());
    assert!(matches!(s.c.try_get_attestation(&1), Err(Ok(Error::NotAttested))));
}

#[test]
fn claim_without_beneficiary_authorization_fails() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    try_attest(&s, &att(&s, 1, 5_000, 2_900)).unwrap();
    let stranger = Address::generate(&s.env);
    s.env.mock_auths(&[MockAuth {
        address: &stranger,
        invoke: &soroban_sdk::testutils::MockAuthInvoke {
            contract: &s.c.address,
            fn_name: "claim",
            args: (1u64,).into_val(&s.env),
            sub_invokes: &[],
        },
    }]);
    assert!(s.c.try_claim(&1).is_err());
    assert_eq!(s.bal(&s.beneficiary), 0);
}

// ---- CONTRACT-03: refund ----
fn try_refund(s: &Setup, id: u64) -> Result<(), Error> {
    match s.c.try_refund(&id) {
        Ok(Ok(())) => Ok(()),
        Err(Ok(e)) => Err(e),
        other => panic!("unexpected: {:?}", other),
    }
}

#[test]
fn refund_after_deadline_returns_reward_to_creator() {
    let s = setup();
    s.create(1).unwrap();
    s.env.ledger().set_timestamp(DEADLINE + 1);
    try_refund(&s, 1).unwrap();
    assert_eq!(s.bal(&s.creator), 10_000);
    assert_eq!(s.bal(&s.c.address), 0);
    assert_eq!(s.c.get_campaign(&1).status, Status::Refunded);
}

#[test]
fn refund_before_or_at_deadline_rejected() {
    let s = setup();
    s.create(1).unwrap();
    assert_eq!(try_refund(&s, 1), Err(Error::DeadlineNotPassed));
    s.env.ledger().set_timestamp(DEADLINE);
    assert_eq!(try_refund(&s, 1), Err(Error::DeadlineNotPassed));
    assert_eq!(s.bal(&s.c.address), REWARD);
}

#[test]
fn claim_after_refund_rejected() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    try_attest(&s, &att(&s, 1, 5_000, 9_000)).unwrap();
    s.env.ledger().set_timestamp(DEADLINE + 1);
    try_refund(&s, 1).unwrap();
    assert_eq!(try_claim(&s, 1), Err(Error::NotFunded));
    assert_eq!(s.bal(&s.beneficiary), 0);
    assert_eq!(s.bal(&s.creator), 10_000);
}

#[test]
fn refund_after_claim_and_double_refund_rejected() {
    let s = setup();
    s.create(1).unwrap();
    after_period(&s);
    try_attest(&s, &att(&s, 1, 5_000, 2_900)).unwrap();
    try_claim(&s, 1).unwrap();
    s.env.ledger().set_timestamp(DEADLINE + 1);
    assert_eq!(try_refund(&s, 1), Err(Error::NotFunded));
    let s2 = setup();
    s2.create(1).unwrap();
    s2.env.ledger().set_timestamp(DEADLINE + 1);
    try_refund(&s2, 1).unwrap();
    assert_eq!(try_refund(&s2, 1), Err(Error::NotFunded));
    assert_eq!(s2.bal(&s2.creator), 10_000);
}

#[test]
fn attest_after_refund_rejected() {
    let s = setup();
    s.create(1).unwrap();
    s.env.ledger().set_timestamp(DEADLINE + 1);
    try_refund(&s, 1).unwrap();
    assert_eq!(try_attest(&s, &att(&s, 1, 5_000, 9_000)), Err(Error::NotFunded));
}

#[test]
fn refund_requires_creator_authorization() {
    let s = setup();
    s.create(1).unwrap();
    s.env.ledger().set_timestamp(DEADLINE + 1);
    let stranger = Address::generate(&s.env);
    s.env.mock_auths(&[MockAuth {
        address: &stranger,
        invoke: &soroban_sdk::testutils::MockAuthInvoke {
            contract: &s.c.address,
            fn_name: "refund",
            args: (1u64,).into_val(&s.env),
            sub_invokes: &[],
        },
    }]);
    assert!(s.c.try_refund(&1).is_err());
    assert_eq!(s.bal(&s.c.address), REWARD);
}
