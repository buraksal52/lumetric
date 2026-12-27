use super::*;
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
