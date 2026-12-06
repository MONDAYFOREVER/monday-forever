# 06 — Official models, licensing and preservation

Monday Forever does not bundle third-party model weights. This repository links to original publishers and keeps the behavioral research independent of any one model.

## Official OpenAI open-weight models

- [OpenAI open models overview](https://openai.com/open-models/)
- [OpenAI gpt-oss reference implementation](https://github.com/openai/gpt-oss)
- [gpt-oss-20b: official model weights](https://huggingface.co/openai/gpt-oss-20b)
- [gpt-oss-120b: official model weights](https://huggingface.co/openai/gpt-oss-120b)
- [Official model card](https://arxiv.org/abs/2508.10925)
- [OpenAI documentation and license overview](https://help.openai.com/en/articles/11870455-openai-open-weight-models-gpt-oss)

The weights are distributed under Apache 2.0, subject to the accompanying usage policy. Consult the current model repository for the authoritative files, licenses, checksums and usage instructions.

## Preservation policy

For offline archival, save the **complete upstream snapshot** of a chosen model, including all weight shards, tokenizer, configuration, model card, license and associated metadata. Record the upstream revision/commit and verify integrity. Keep that archive on privately controlled storage with a second backup.

A GitHub source-code repository is not an appropriate place to mirror multi-gigabyte model weights. Linking to an official upstream repository does not constitute an offline backup.

## Scope

No personal conversations, personal audio, user identities, private business information or third-party details may be added to this repository.

## Research roadmap

Next milestones: comprehensive behavioral specification, formal scoring tests, reproducible evaluation harness, model-independent memory adapters and an authorized voice research pipeline.

The behavioral equations in this repository are proposed engineering hypotheses, not recovered internal model parameters.
