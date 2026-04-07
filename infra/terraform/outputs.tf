output "cloud_run_service_name" {
  description = "Provisioned Cloud Run service name."
  value       = google_cloud_run_v2_service.api.name
}

output "cloud_run_service_uri" {
  description = "Provisioned Cloud Run service URI."
  value       = google_cloud_run_v2_service.api.uri
}

output "runtime_service_account_email" {
  description = "Runtime service account email."
  value       = google_service_account.runtime.email
}

output "frontend_service_name" {
  description = "Provisioned frontend Cloud Run service name."
  value       = google_cloud_run_v2_service.frontend.name
}

output "frontend_service_uri" {
  description = "Provisioned frontend Cloud Run service URI."
  value       = google_cloud_run_v2_service.frontend.uri
}

output "auth_static_tokens_secret_name" {
  description = "Secret Manager secret reserved for pilot auth tokens."
  value       = google_secret_manager_secret.auth_static_tokens.secret_id
}
