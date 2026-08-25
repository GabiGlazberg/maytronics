module "funny_jokes_table" {
  source = "./modules/funny-jokes-table"

  table_name = "funny-jokes"
}

moved {
  from = aws_dynamodb_table.funny_jokes
  to   = module.funny_jokes_table.aws_dynamodb_table.this
}
