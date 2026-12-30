storage "file" {
  path = "/Users/dartangyn/projects/sovereign-vault/data"
}

listener "tcp" {
  address     = "127.0.0.1:8300"
  tls_disable = "true"
}

api_addr = "http://127.0.0.1:8300"
ui = true
