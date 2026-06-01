const { expect } = require("chai");
const { ethers } = require("hardhat");
const { anyValue } = require("@nomicfoundation/hardhat-chai-matchers/withArgs");

describe("FHEResultStorage", function () {
  async function deployFixture() {
    const [owner, other] = await ethers.getSigners();
    const Factory = await ethers.getContractFactory("FHEResultStorage");
    const contract = await Factory.deploy();
    await contract.waitForDeployment();
    return { contract, owner, other };
  }

  it("stores a result and emits ResultSubmitted", async function () {
    const { contract, owner } = await deployFixture();
    const resultId = ethers.id("encrypted-total-v1");
    const resultHash = ethers.sha256(ethers.toUtf8Bytes("serialized-ciphertext"));
    const plaintextResult = 19899;

    await expect(contract.submitResult(resultId, resultHash, plaintextResult))
      .to.emit(contract, "ResultSubmitted")
      .withArgs(resultId, resultHash, plaintextResult, owner.address, anyValue);

    const stored = await contract.getResult(resultId);
    expect(stored[0]).to.equal(resultId);
    expect(stored[1]).to.equal(resultHash);
    expect(stored[2]).to.equal(plaintextResult);
    expect(stored[3]).to.equal(owner.address);
    expect(await contract.hasResult(resultId)).to.equal(true);
    expect(await contract.getResultCount()).to.equal(1);
    expect(await contract.getAllResultIds()).to.deep.equal([resultId]);
  });

  it("rejects duplicate result ids", async function () {
    const { contract } = await deployFixture();
    const resultId = ethers.id("duplicate");
    const resultHash = ethers.sha256(ethers.toUtf8Bytes("first"));

    await contract.submitResult(resultId, resultHash, 1);
    await expect(contract.submitResult(resultId, resultHash, 2))
      .to.be.revertedWithCustomError(contract, "ResultAlreadyExists")
      .withArgs(resultId);
  });
});
