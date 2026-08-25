resource "aws_dynamodb_table" "this" {
  name                        = var.table_name
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "joke_id"
  deletion_protection_enabled = false

  attribute {
    name = "joke_id"
    type = "S"
  }
}
