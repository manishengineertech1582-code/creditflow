locals {
  backend_runtime_env = {
    ENVIRONMENT               = var.environment
    API_HOST                  = "0.0.0.0"
    API_PORT                  = "8000"
    STORAGE_BACKEND           = var.storage_backend
    SQLITE_DATABASE_PATH      = var.sqlite_database_path
    UPLOADS_DIRECTORY         = var.uploads_directory
    RETRIEVAL_BACKEND_KIND    = var.retrieval_backend_kind
    AUTH_ENABLED              = tostring(var.auth_enabled)
    AUTH_MODE                 = var.auth_mode
    STRUCTURED_LOGGING_ENABLED = "true"
    TRACING_ENABLED           = "true"
  }
}

resource "google_secret_manager_secret" "auth_static_tokens" {
  secret_id = var.auth_static_tokens_secret_name

  replication {
    auto {}
  }
}

resource "google_cloud_run_v2_service" "frontend" {
  name                = var.frontend_service_name
  location            = var.region
  deletion_protection = false
  ingress             = "INGRESS_TRAFFIC_ALL"

  labels = local.labels

  template {
    timeout = "300s"
    labels  = local.labels

    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    containers {
      image = var.frontend_image

      ports {
        container_port = var.frontend_container_port
      }

      env {
        name  = "VITE_API_BASE_URL"
        value = var.frontend_api_base_url
      }
    }
  }
}
