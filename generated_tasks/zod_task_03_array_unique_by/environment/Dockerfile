FROM node:20-bookworm-slim

RUN apt-get update && apt-get install -y --no-install-recommends     git ca-certificates python3     && rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN git clone https://github.com/colinhacks/zod.git /app     && git checkout ca42965df46b2f7e2747db29c40a26bcb32a51d5

RUN corepack enable && pnpm install --frozen-lockfile && pnpm build

# Prevent git history leakage of any future commits while keeping working tree intact for git apply
RUN git remote remove origin || true
