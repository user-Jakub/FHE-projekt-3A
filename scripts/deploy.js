const hre = require("hardhat");

async function main() {
  const FHEResultStorage = await hre.ethers.getContractFactory("FHEResultStorage");
  const storage = await FHEResultStorage.deploy();
  await storage.waitForDeployment();

  const address = await storage.getAddress();
  console.log(`FHEResultStorage deployed to: ${address}`);
  console.log("Copy this address into CONTRACT_ADDRESS in your .env file.");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
