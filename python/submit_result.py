"""Submit the off-chain FHE result commitment to a local Ethereum contract."""

from __future__ import annotations

from web3 import Web3

from utils import CONTRACT_ARTIFACT_FILE, FHE_RESULT_FILE, load_json, require_env_vars


def submit_result() -> None:
    env = require_env_vars("RPC_URL", "PRIVATE_KEY", "CONTRACT_ADDRESS")
    if not FHE_RESULT_FILE.exists():
        raise FileNotFoundError(f"Missing {FHE_RESULT_FILE}. Run python python/fhe_compute.py first.")
    if not CONTRACT_ARTIFACT_FILE.exists():
        raise FileNotFoundError(
            f"Missing {CONTRACT_ARTIFACT_FILE}. Run npx hardhat compile first."
        )

    result = load_json(FHE_RESULT_FILE)
    artifact = load_json(CONTRACT_ARTIFACT_FILE)
    abi = artifact["abi"]

    web3 = Web3(Web3.HTTPProvider(env["RPC_URL"]))
    if not web3.is_connected():
        raise ConnectionError(f"Could not connect to Ethereum RPC URL: {env['RPC_URL']}")

    account = web3.eth.account.from_key(env["PRIVATE_KEY"])
    contract = web3.eth.contract(
        address=Web3.to_checksum_address(env["CONTRACT_ADDRESS"]), abi=abi
    )

    result_id = Web3.to_bytes(hexstr=result["result_id"])
    result_hash = Web3.to_bytes(hexstr=result["result_hash"])
    plaintext_result = int(result["plaintext_total_scaled_cents"])

    nonce = web3.eth.get_transaction_count(account.address)
    transaction = contract.functions.submitResult(
        result_id, result_hash, plaintext_result
    ).build_transaction(
        {
            "from": account.address,
            "nonce": nonce,
            "chainId": web3.eth.chain_id,
            "gas": 300_000,
            "gasPrice": web3.eth.gas_price,
        }
    )
    signed = account.sign_transaction(transaction)
    raw_transaction = getattr(signed, "rawTransaction", None) or signed.raw_transaction
    tx_hash = web3.eth.send_raw_transaction(raw_transaction)
    receipt = web3.eth.wait_for_transaction_receipt(tx_hash)

    print("Submitted FHE result commitment to Ethereum.")
    print(f"Submitter: {account.address}")
    print(f"Contract: {env['CONTRACT_ADDRESS']}")
    print(f"Transaction hash: {receipt.transactionHash.hex()}")
    print(f"Block number: {receipt.blockNumber}")
    print(f"Stored plaintextResult: {plaintext_result} cents")
    print(f"Stored resultHash: {result['result_hash']}")


if __name__ == "__main__":
    submit_result()
