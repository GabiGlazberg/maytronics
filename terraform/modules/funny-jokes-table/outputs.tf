output "table_name" {
  description = "Name of the provisioned DynamoDB table."
  value       = aws_dynamodb_table.this.name
}
