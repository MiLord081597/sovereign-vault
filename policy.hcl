# Active Vault OSS 2.2.2 (:8300) read-only runtime baseline (matches baxter-runtime-read)
path "secret/data/baxter/runtime" {
  capabilities = ["read"]
}
path "secret/metadata/baxter/runtime" {
  capabilities = ["read", "list"]
}
