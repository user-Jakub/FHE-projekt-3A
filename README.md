# Demo FHE off-chain z Ethereum

Projekt edukacyjny dla **wariantu 3A – obliczenia off-chain na zaszyfrowanych danych**.

To repozytorium pokazuje, w jaki sposób wartości transakcyjne mogą zostać zaszyfrowane w Pythonie, przetworzone poza łańcuchem z użyciem w pełni homomorficznego szyfrowania (FHE), zweryfikowane lokalnie przez odszyfrowanie, a następnie zapisane jako zobowiązanie w smart kontrakcie Ethereum działającym na lokalnym blockchainie Hardhat.

## Struktura repozytorium

```text
fhe-offchain-ethereum/
├── README.md
├── requirements.txt
├── .env.example
├── python/
│   ├── encrypt_transactions.py
│   ├── fhe_compute.py
│   ├── benchmark_params.py
│   ├── submit_result.py
│   ├── utils.py
│   └── data/
│       └── transactions.json
├── contracts/
│   └── FHEResultStorage.sol
├── scripts/
│   └── deploy.js
├── test/
│   └── FHEResultStorage.test.js
├── hardhat.config.js
├── package.json
└── results/
    └── benchmark_results.csv
```

## Opis projektu

Projekt modeluje prosty przepływ analizy płatności:

1. Plik JSON zawiera przykładowe transakcje z polami `transaction_id`, `sender`, `receiver` oraz `amount`.
2. Python szyfruje kwoty transakcji jako wektory CKKS przy użyciu biblioteki TenSEAL.
3. Python wykonuje zaszyfrowane obliczenia off-chain:
   - sumę wszystkich zaszyfrowanych kwot transakcji,
   - pogrupowane zaszyfrowane sumy według nadawcy,
   - mnożenie zaszyfrowanych sum przez stałe, takie jak stawki opłat i wagi ryzyka,
   - małą demonstrację mnożenia wartości zaszyfrowanej przez wartość zaszyfrowaną.
4. Python odszyfrowuje wyniki lokalnie wyłącznie w celu walidacji demonstracyjnej.
5. Python oblicza skrót SHA-256 ze zserializowanego zaszyfrowanego wyniku.
6. Ethereum przechowuje zobowiązanie w postaci skrótu oraz opcjonalny demonstracyjny wynik jawny w smart kontrakcie Solidity.

## Architektura

```text
transactions.json
      │
      ▼
Python + TenSEAL
  - utworzenie kontekstu CKKS
  - zaszyfrowanie kwot
  - wykonanie obliczeń na szyfrogramach off-chain
  - lokalne odszyfrowanie wyłącznie do weryfikacji
  - obliczenie skrótu zserializowanego zaszyfrowanego wyniku
      │
      ▼
transakcja web3.py
      │
      ▼
lokalny węzeł Ethereum Hardhat
      │
      ▼
FHEResultStorage.sol
  - resultId
  - resultHash
  - opcjonalny plaintextResult
  - submitter
  - timestamp
```

Ethereum jest używane jako niezmienny dziennik audytowy dla wyniku lub zobowiązania do wyniku. Ethereum **nie** wykonuje obliczeń FHE.

## Konfiguracja na macOS

Poniższe komendy zakładają użycie **zsh**

### 1. narzędzia wiersza poleceń Xcode

```zsh
xcode-select --install
```

### 2. Homebrew

```zsh
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Po instalacji wykonywać dalsze komendy napisane przez Homebrew w terminalu

### 3. Python, Node.js LTS i Git

```zsh
brew install python node git
```

Opcjonalna instalacja `pyenv`

```zsh
brew install pyenv
pyenv install 3.11
pyenv local 3.11
```

## Instalacja zależności

### Python

```zsh
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

Główną zależnością Pythona jest TenSEAL.

### Zależności Node.js

```zsh
npm install
```

## Uruchomienie części Ethereum lokalnie

### Terminal 1: lokalny węzeł Hardhat

Pozostaw ten terminal uruchomiony:

```zsh
npx hardhat node
```

Hardhat wypisze lokalne konta i klucze prywatne. Te klucze służą wyłącznie do lokalnego wykorzystania.

### Terminal 2: kompilacja i wdrożenie kontraktu

```zsh
npx hardhat compile
npx hardhat run scripts/deploy.js --network localhost
```

Oczekiwany wynik będzie podobny do:

```text
FHEResultStorage deployed to: 0x5FbDB2315678afecb367f032d93F642f64180aa3
Copy this address into CONTRACT_ADDRESS in your .env file.
```

## Konfiguracja `.env`

Skopiuj plik przykładowy:

```zsh
cp .env.example .env
```

Edytuj `.env`:

```zsh
nano .env
```

Użyj adresu RPC Hardhat, jednego z kluczy prywatnych wypisanych przez `npx hardhat node` oraz adresu wdrożonego kontraktu:

```text
RPC_URL=http://127.0.0.1:8545
PRIVATE_KEY=replace_with_one_local_hardhat_private_key
CONTRACT_ADDRESS=replace_with_deployed_contract_address
```

## Uruchomienie przepływu FHE w Pythonie

### 1. Zaszyfrowanie transakcji

```zsh
python python/encrypt_transactions.py
```

Oczekiwany wynik będzie podobny do:

```text
Encrypted transaction amounts with TenSEAL CKKS.
Transactions encrypted: 6
Encryption wall time: 0.1234 seconds
Encrypted data: .../results/encrypted_transactions.json
Secret context for local demo decryption: .../results/ckks_secret_context.tenseal
Public context for computation-only workflows: .../results/ckks_public_context.tenseal
```

### 2. Uruchomienie zaszyfrowanych obliczeń off-chain

```zsh
python python/fhe_compute.py
```

Oczekiwany wynik będzie podobny do:

```text
Completed off-chain encrypted computation.
Encrypted sum decrypted for demo validation: 198.9900
Expected plaintext sum: 198.9900
Encrypted fee total at 2.50%: 4.9748
Grouped encrypted totals by sender:
  Alice: 106.6400
  Bob: 83.6000
  Charlie: 8.7500
SHA-256 commitment to encrypted total: 0x...
Result file: .../results/fhe_result.json
```

Odszyfrowane wartości są wypisywane wyłącznie w celu walidacji. Zaszyfrowane obliczenia wykonywane są przed tym krokiem walidacyjnym.

### 3. Wykonanie benchmarków szyfrowania

```zsh
python python/benchmark_params.py
```

Oczekiwany wynik będzie podobny do:

```text
Benchmarking balanced_8192_scale_2_40...
Benchmarking faster_8192_scale_2_30...
Benchmarking larger_16384_scale_2_40...
Benchmark results saved to .../results/benchmark_results.csv
```

Plik CSV zawiera:

- stopień modułu wielomianowego,
- rozmiary modułów współczynników,
- skalę globalną,
- czas tworzenia kontekstu,
- czas szyfrowania,
- czas dodawania,
- czas mnożenia,
- czas odszyfrowywania,
- rozmiar zserializowanego szyfrogramu w bajtach.

### 4. Wysłanie wyników do Ethereum

```zsh
python python/submit_result.py
```

Oczekiwany wynik będzie podobny do:

```text
Submitted FHE result commitment to Ethereum.
Submitter: 0x...
Contract: 0x...
Transaction hash: 0x...
Block number: 2
Stored plaintextResult: 19899 cents
Stored resultHash: 0x...
```

`plaintextResult` jest przechowywany jako wartość w centach wyłącznie dla czytelności demonstracji. W przepływie nastawionym na prywatność należy przesłać `0` albo usunąć ujawnianie wyniku jawnego i pozostawić tylko zobowiązanie w postaci skrótu.

## Uruchomienie testów

Solidity:

```zsh
npx hardhat test
```

Oczekiwany wynik:

```text
FHEResultStorage
  ✔ stores a result and emits ResultSubmitted
  ✔ rejects duplicate result ids
```

Uruchomienie skryptów Pythona jako testów integracyjnych:

```zsh
python python/encrypt_transactions.py
python python/fhe_compute.py
python python/benchmark_params.py
```

## Przewodnik po plikach

### `python/data/transactions.json`

Mały przykładowy zbiór danych z sześcioma rekordami transakcji. Kwoty są celowo prostymi liczbami dziesiętnymi, aby wyniki można było sprawdzić ręcznie.

### `python/utils.py`

Wspólne ścieżki, pomocnicze funkcje JSON, tworzenie kontekstu CKKS TenSEAL, funkcje pomocnicze SHA-256 oraz walidacja pliku `.env`.

### `python/encrypt_transactions.py`

Tworzy kontekst CKKS, szyfruje każdą kwotę transakcji, serializuje szyfrogramy jako Base64 i zapisuje zarówno kontekst publiczny, jak i sekretny. Kontekst sekretny służy wyłącznie do lokalnego edukacyjnego odszyfrowywania.

### `python/fhe_compute.py`

Ładuje zaszyfrowane wartości i wykonuje zaszyfrowane dodawanie, pogrupowane zaszyfrowane dodawanie, mnożenie przez stałe oraz demonstrację kwadratu wartości zaszyfrowanej. Lokalnie odszyfrowuje wyniki w celu walidacji i zapisuje skrót wyniku do przesłania do Ethereum.

### `python/benchmark_params.py`

Uruchamia ten sam mały zestaw obliczeń dla wielu zestawów parametrów CKKS i zapisuje pomiary do pliku `results/benchmark_results.csv`.

### `python/submit_result.py`

Używa web3.py do wywołania `submitResult(bytes32,bytes32,int256)` na wdrożonym kontrakcie Solidity.

### `contracts/FHEResultStorage.sol`

Przechowuje `resultId`, `resultHash`, opcjonalny `plaintextResult`, `submitter` oraz `timestamp`. Emituje zdarzenie `ResultSubmitted` dla każdego zgłoszenia.

### `scripts/deploy.js`

Wdraża kontrakt do skonfigurowanej sieci Hardhat i wypisuje adres kontraktu.

### `test/FHEResultStorage.test.js`

Testy Hardhat sprawdzające zgłoszenie wyniku oraz odrzucenie duplikatu.
