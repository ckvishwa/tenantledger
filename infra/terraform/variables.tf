variable "region" {
  type    = string
  default = "eu-west-1"
}

variable "vpc_id" {
  type        = string
  description = "VPC the app and database run in."
}

variable "load_balancer_security_group_id" {
  type        = string
  description = "Security group of the load balancer in front of the app."
}
