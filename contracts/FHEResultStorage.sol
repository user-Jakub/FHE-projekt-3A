// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title FHEResultStorage
/// @notice Stores commitments and optional demo plaintext outputs for off-chain FHE computations.
contract FHEResultStorage {
    struct ComputationResult {
        bytes32 resultId;
        bytes32 resultHash;
        int256 plaintextResult;
        address submitter;
        uint256 timestamp;
        bool exists;
    }

    mapping(bytes32 => ComputationResult) private results;
    bytes32[] private resultIds;

    event ResultSubmitted(
        bytes32 indexed resultId,
        bytes32 resultHash,
        int256 plaintextResult,
        address indexed submitter,
        uint256 timestamp
    );

    error ResultAlreadyExists(bytes32 resultId);
    error ResultDoesNotExist(bytes32 resultId);
    error EmptyResultId();
    error EmptyResultHash();

    /// @notice Store a new off-chain computation result.
    /// @param resultId Unique identifier for this computation output.
    /// @param resultHash SHA-256 hash/commitment of the serialized encrypted result.
    /// @param plaintextResult Optional demo plaintext value, e.g. total in cents. Use 0 if not disclosed.
    function submitResult(bytes32 resultId, bytes32 resultHash, int256 plaintextResult) external {
        if (resultId == bytes32(0)) revert EmptyResultId();
        if (resultHash == bytes32(0)) revert EmptyResultHash();
        if (results[resultId].exists) revert ResultAlreadyExists(resultId);

        results[resultId] = ComputationResult({
            resultId: resultId,
            resultHash: resultHash,
            plaintextResult: plaintextResult,
            submitter: msg.sender,
            timestamp: block.timestamp,
            exists: true
        });
        resultIds.push(resultId);

        emit ResultSubmitted(resultId, resultHash, plaintextResult, msg.sender, block.timestamp);
    }

    /// @notice Return a stored result by id.
    function getResult(bytes32 resultId)
        external
        view
        returns (
            bytes32 storedResultId,
            bytes32 resultHash,
            int256 plaintextResult,
            address submitter,
            uint256 timestamp
        )
    {
        ComputationResult memory result = results[resultId];
        if (!result.exists) revert ResultDoesNotExist(resultId);
        return (
            result.resultId,
            result.resultHash,
            result.plaintextResult,
            result.submitter,
            result.timestamp
        );
    }

    /// @notice Return whether a result id has been submitted.
    function hasResult(bytes32 resultId) external view returns (bool) {
        return results[resultId].exists;
    }

    /// @notice Return all submitted result ids.
    function getAllResultIds() external view returns (bytes32[] memory) {
        return resultIds;
    }

    /// @notice Return the number of submitted results.
    function getResultCount() external view returns (uint256) {
        return resultIds.length;
    }
}
