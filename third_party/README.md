# Reference checkout (not redistributed)

The local `LPA-NN/` directory is an unmodified reference clone of
https://github.com/aboulle/LPA-NN at
`87f54292b29ae8b2ff40b00b6b9fb549d36ea23f`.

Recreate it with:

```sh
git clone https://github.com/aboulle/LPA-NN.git third_party/LPA-NN
git -C third_party/LPA-NN checkout 87f54292b29ae8b2ff40b00b6b9fb549d36ea23f
```

The upstream tree has no license file at that revision. Public access does not
establish redistribution permission. The clone, weights and pickle are ignored
by this project's Git configuration. Dataset Etalab 2.0 licensing is distinct
from repository licensing. See the audit before redistributing upstream assets.
