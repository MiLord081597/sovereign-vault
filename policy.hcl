# Active Vault OSS 2.2.2 (:8300) read-only runtime baseline
path "secret/data/baxter/runtime" {
  capabilities = ["read"]
}
path "secret/metadata/baxter/runtime" {
  capabilities = ["read", "list"]
}
path "secret/data/portfolio" {
  capabilities = ["read"]
}
path "secret/data/paper_portfolio" {
  capabilities = ["read"]
}
path "secret/data/webull" {
  capabilities = ["read"]
}

path "secret/data/google_genai" {
  capabilities = ["read"]
}
path "secret/metadata/google_genai" {
  capabilities = ["read", "list"]
}
