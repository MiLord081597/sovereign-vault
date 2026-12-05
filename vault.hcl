storage "file" {
  path = "/Users/milord081597/sovereign_node/vault/data"
}

listener "tcp" {
  address     = "127.0.0.1:8200"
  tls_disable = "true"
}

api_addr = "http://127.0.0.1:8200"
ui = true
