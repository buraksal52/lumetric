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
    /// Attestation fields differ from the fixed campaign terms.
    Mismatch = 4,
    /// Attestation expired, or the claim deadline has passed.
    Expired = 5,
    AlreadyAttested = 6,
    NotAttested = 7,
    /// Campaign is not in the `Funded` state (already claimed).
    NotFunded = 8,
    /// Example policy: reward must not exceed the attested cost.
    PolicyRejected = 9,
    /// Attestation refers to a period that has not ended yet.
    PeriodNotEnded = 10,
    /// Refund requested before the claim deadline has passed.
    DeadlineNotPassed = 11,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Status {
    /// Reward deposited, nothing paid out or returned yet.
    Funded,
    /// Reward paid to the beneficiary. Final.
    Claimed,
    /// Reward returned to the creator after the deadline. Final.
    Refunded,
}

/// Result submitted by the authorized attestor. It binds a cost estimate to one campaign.
#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Attestation {
    pub campaign_id: u64,
    pub target: Address,
    pub period_start: u64,
    pub period_end: u64,
    pub model_version: String,
    pub policy_hash: BytesN<32>,
    /// Estimated cost in `unit`; must be >= 0.
    pub cost: i128,
    pub unit: Symbol,
    /// SHA-256 of the evidence JSON (integrity of a file only; the contract cannot check it).
    pub evidence_hash: BytesN<32>,
    /// Unix seconds; the attestation is rejected at or after this time.
    pub expires_at: u64,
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
    Attestation(u64),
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

    /// Stores an attestation for a campaign. Only the campaign's attestor may call it; at most one per campaign.
    pub fn attest(env: Env, a: Attestation) -> Result<(), Error> {
        let c = load(&env, a.campaign_id)?;
        c.attestor.require_auth();
        let now = env.ledger().timestamp();
        if c.status != Status::Funded {
            return Err(Error::NotFunded);
        }
        if a.target != c.target
            || a.period_start != c.period_start
            || a.period_end != c.period_end
            || a.model_version != c.model_version
            || a.policy_hash != c.policy_hash
            || a.unit != c.cost_unit
        {
            return Err(Error::Mismatch);
        }
        if a.cost < 0 {
            return Err(Error::InvalidParams);
        }
        if now < c.period_end {
            return Err(Error::PeriodNotEnded);
        }
        if now >= a.expires_at || now > c.claim_deadline {
            return Err(Error::Expired);
        }
        let key = DataKey::Attestation(a.campaign_id);
        if env.storage().persistent().has(&key) {
            return Err(Error::AlreadyAttested);
        }
        env.storage().persistent().set(&key, &a);
        env.storage().persistent().extend_ttl(&key, TTL_THRESHOLD, TTL_BUMP);
        Ok(())
    }

    pub fn get_attestation(env: Env, id: u64) -> Result<Attestation, Error> {
        env.storage().persistent().get(&DataKey::Attestation(id)).ok_or(Error::NotAttested)
    }

    /// Pays the reward to the beneficiary once, if the attestation is still valid and the example policy
    /// (reward <= attested cost) passes. The beneficiary must authorize.
    pub fn claim(env: Env, id: u64) -> Result<(), Error> {
        let mut c = load(&env, id)?;
        c.beneficiary.require_auth();
        if c.status != Status::Funded {
            return Err(Error::NotFunded);
        }
        let a = Self::get_attestation(env.clone(), id)?;
        let now = env.ledger().timestamp();
        if now >= a.expires_at || now > c.claim_deadline {
            return Err(Error::Expired);
        }
        if c.reward > a.cost {
            return Err(Error::PolicyRejected);
        }
        c.status = Status::Claimed;
        env.storage().persistent().set(&DataKey::Campaign(id), &c);
        token::Client::new(&env, &c.token).transfer(&env.current_contract_address(), &c.beneficiary, &c.reward);
        Ok(())
    }

    /// Returns the unclaimed reward to the creator once the claim deadline has passed. Final: later claims fail.
    pub fn refund(env: Env, id: u64) -> Result<(), Error> {
        let mut c = load(&env, id)?;
        c.creator.require_auth();
        if c.status != Status::Funded {
            return Err(Error::NotFunded);
        }
        if env.ledger().timestamp() <= c.claim_deadline {
            return Err(Error::DeadlineNotPassed);
        }
        c.status = Status::Refunded;
        env.storage().persistent().set(&DataKey::Campaign(id), &c);
        token::Client::new(&env, &c.token).transfer(&env.current_contract_address(), &c.creator, &c.reward);
        Ok(())
    }

    pub fn get_campaign(env: Env, id: u64) -> Result<Campaign, Error> {
        load(&env, id)
    }
}

#[cfg(test)]
mod test;
