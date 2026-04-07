variable "project_id" {
  description = "Google Cloud project identifier."
  type        = string
}

variable "region" {
  description = "Deployment region for Cloud Run resources."
  type        = string
  default     = "us-central1"
}

variable "environment" {
  description = "Named environment label used for runtime configuration and resource labels."
  type        = string
  default     = "staging"
}

variable "service_name" {
  description = "Cloud Run service name for the backend API."
  type        = string
  default     = "creditflow-api"
}

variable "api_image" {
  description = "Container image URI for the backend runtime."
  type        = string
}

variable "min_instances" {
  description = "Minimum Cloud Run instances kept warm."
  type        = number
  default     = 0
}

variable "max_instances" {
  description = "Maximum Cloud Run instances allowed to scale."
  type        = number
  default     = 3
}

variable "max_concurrency" {
  description = "Maximum concurrent requests served per instance."
  type        = number
  default     = 20
}

variable "request_timeout_seconds" {
  description = "HTTP request timeout in seconds."
  type        = number
  default     = 300
}

variable "cpu" {
  description = "CPU limit for the backend container."
  type        = string
  default     = "1"
}

variable "memory" {
  description = "Memory limit for the backend container."
  type        = string
  default     = "1Gi"
}

variable "storage_backend" {
  description = "Runtime storage backend wired into the backend container for pilot deployments."
  type        = string
  default     = "sqlite"
}

variable "sqlite_database_path" {
  description = "SQLite database path used by single-instance pilot deployments."
  type        = string
  default     = "/var/creditflow/creditflow.db"
}

variable "uploads_directory" {
  description = "Filesystem directory used for uploaded document objects."
  type        = string
  default     = "/var/creditflow/uploads"
}

variable "retrieval_backend_kind" {
  description = "Retrieval backend mode wired into the backend container."
  type        = string
  default     = "local"
}

variable "auth_enabled" {
  description = "Whether auth-protected routes are enabled in the pilot runtime."
  type        = bool
  default     = true
}

variable "auth_mode" {
  description = "Authentication mode used by the pilot runtime."
  type        = string
  default     = "static_token"
}

variable "auth_static_tokens_secret_name" {
  description = "Secret Manager secret name reserved for pilot static-token material."
  type        = string
  default     = "creditflow-static-tokens"
}

variable "frontend_service_name" {
  description = "Cloud Run service name for the frontend UI."
  type        = string
  default     = "creditflow-ui"
}

variable "frontend_image" {
  description = "Container image URI for the frontend runtime."
  type        = string
  default     = "us-docker.pkg.dev/example/creditflow/ui:pilot"
}

variable "frontend_container_port" {
  description = "Frontend container port."
  type        = number
  default     = 4173
}

variable "frontend_api_base_url" {
  description = "Frontend-visible API base URL."
  type        = string
  default     = "/api/v1"
}
