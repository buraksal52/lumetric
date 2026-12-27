#![no_std]
//! Optional reward gate (CONTRACT-01..03). The contract does NOT verify Stellar history or the cost calculation.
//! It trusts one authorized attestor fixed per campaign (see docs/ARCHITECTURE.md section 9).
use soroban_sdk::{
    contract, contracterror, contractimpl, contracttype, token, Address, BytesN, Env, String, Symbol,
};

const DAY_IN_LEDGERS: u32 = 17_280;
const TTL_BUMP: u32 = 30 * DAY_IN_LEDGERS;
const TTL_THRESHOLD: u32 = TTL_BUMP - DAY_IN_LEDGERS;

#[contracterror]
#[derive(Copy, Clone, Debug, Eq, PartialEq)]
#[repr(u32)]
pub enum Error {
    CampaignExists = 1,
    CampaignNotFound = 2,
    InvalidParams = 3,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Status {
    /// Reward deposited, nothing paid out or returned yet.
    Funded,
}

/// Fixed campaign terms. None of these fields can be changed after creation.
#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Campaign {
    pub creator: Address,
    /// Observed account whose activity is measured.
    pub target: Address,
    /// Receives the reward on a valid claim.
    pub beneficiary: Address,
    /// Reward token (Stellar Asset Contract or other SEP-41 token).
    pub token: Address,
    /// Reward amount in the token's smallest unit; must be > 0.
    pub reward: i128,
    /// Measurement period `[period_start, period_end)`, unix seconds UTC.
    pub period_start: u64,
    pub period_end: u64,
    /// Last moment a claim is accepted; refunds are possible after it.
    pub claim_deadline: u64,
    /// The only address allowed to submit attestations for this campaign.
    pub attestor: Address,
    /// Hash identifying the versioned payment policy.
    pub policy_hash: BytesN<32>,
    /// Scenario/model version the attestation must carry (e.g. "controlled_target@0.1.0").
    pub model_version: String,
    /// Unit label the attested cost must carry (e.g. "XLM_STROOPS"); must be expressed in the reward token's smallest unit for the example policy.
    pub cost_unit: Symbol,
    pub status: Status,
}

#[contracttype]
enum DataKey {
    Campaign(u64),
}

#[contract]
pub struct RewardGate;

fn load(env: &Env, id: u64) -> Result<Campaign, Error> {
    let key = DataKey::Campaign(id);
    let c: Campaign = env.storage().persistent().get(&key).ok_or(Error::CampaignNotFound)?;
    env.storage().persistent().extend_ttl(&key, TTL_THRESHOLD, TTL_BUMP);
    Ok(c)
}

#[contractimpl]
impl RewardGate {
    /// Spike function used to verify the Python -> Soroban call path (DISC-03).
    pub fn ping(_env: Env, n: u32) -> u32 {
        n + 1
    }

    /// Creates a campaign and deposits the reward from `creator` into the contract in one atomic step.
    /// `creator` must authorize the call (and the token transfer). `id` is chosen by the caller and must be unused.
    #[allow(clippy::too_many_arguments)]
    pub fn create_campaign(
        env: Env,
        id: u64,
        creator: Address,
        target: Address,
        beneficiary: Address,
        token: Address,
        reward: i128,
        period_start: u64,
        period_end: u64,
        claim_deadline: u64,
        attestor: Address,
        policy_hash: BytesN<32>,
        model_version: String,
        cost_unit: Symbol,
    ) -> Result<(), Error> {
        creator.require_auth();
        if reward <= 0 || period_start >= period_end || claim_deadline <= period_end {
            return Err(Error::InvalidParams);
        }
        if claim_deadline <= env.ledger().timestamp() {
            return Err(Error::InvalidParams);
        }
        let key = DataKey::Campaign(id);
        if env.storage().persistent().has(&key) {
            return Err(Error::CampaignExists);
        }
        token::Client::new(&env, &token).transfer(&creator, &env.current_contract_address(), &reward);
        let c = Campaign {
            creator,
            target,
            beneficiary,
            token,
            reward,
            period_start,
            period_end,
            claim_deadline,
            attestor,
            policy_hash,
            model_version,
            cost_unit,
            status: Status::Funded,
        };
        env.storage().persistent().set(&key, &c);
        env.storage().persistent().extend_ttl(&key, TTL_THRESHOLD, TTL_BUMP);
        Ok(())
    }

    pub fn get_campaign(env: Env, id: u64) -> Result<Campaign, Error> {
        load(&env, id)
    }
}

#[cfg(test)]
mod test;
