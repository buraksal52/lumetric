#![no_std]
use soroban_sdk::{contract, contractimpl};

/// Skeleton only (DISC-01/DISC-03 spike). Campaign, attestation, claim and refund logic arrive in CONTRACT-01..03.
#[contract]
pub struct RewardGate;

#[contractimpl]
impl RewardGate {
    /// Spike function used to verify the Python -> Soroban call path.
    pub fn ping(_env: soroban_sdk::Env, n: u32) -> u32 {
        n + 1
    }
}

#[cfg(test)]
mod test;
