# Main run inference results

All ten pinned checkpoints completed the 456-item run on two Kaggle T4 GPUs. The exports cover all 9,120 model × item × wording combinations and 4,560 model × item pairs. The item IDs and texts match the existing analysis input. Each model revision and the item, prompt pack, and runner hashes were checked against the archived outputs. All paired scores and decisions were reproduced from the saved log probabilities. [Private Kaggle run](https://www.kaggle.com/code/pradyumnawagholikar/afd-main-456-paired?scriptVersionId=380664536) · [Kaggle output files](https://www.kaggle.com/code/pradyumnawagholikar/afd-main-456-paired/output?scriptVersionId=380664536).

- [Paired scores](inputs/paired_scores.csv) contains one row per model and item. The score is the Yes-vs-No log-odds under W1 minus the Yes-vs-No log-odds under W2. A score above zero flags a fallacy.
- [Per-wording scores](inputs/per_wording_scores.csv) contains both answer log probabilities, their combined probability mass, and the parsed label where available.
- [Run manifest](inputs/run_manifest.json) records the source commit, input and prompt hashes, and completion status of each checkpoint.

Join on `item_id` and apply the team's analysis exclusions, including `EXP01_0122` and items whose review labels disagree with their intended labels. The inference exports include every item, with raw prompts and generated text available in the private Kaggle output.

Downloaded Kaggle ZIP SHA-256 `4bd081066b95894cfe1a79bf8bb80953af544217510bbf488de4899d91615271`.
