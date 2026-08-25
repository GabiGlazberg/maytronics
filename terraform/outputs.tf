output "dynamodb_table_name" {
  description = "The DynamoDB table used by the Funny Jokes API."
  value       = module.funny_jokes_table.table_name
}
