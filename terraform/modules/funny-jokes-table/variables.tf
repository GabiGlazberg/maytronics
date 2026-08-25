variable "table_name" {
  description = "Name of the DynamoDB table used by the Funny Jokes API."
  type        = string

  validation {
    condition     = var.table_name == "funny-jokes"
    error_message = "The assignment table name must be exactly funny-jokes."
  }
}
