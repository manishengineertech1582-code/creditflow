terraform {
  required_version = ">= 1.6.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

locals {
  labels = {
    application = "creditflow"
    environment = var.environment
    managed_by  = "terraform"
    scaffold    = "true"
  }
}

resource "google_service_account" "runtime" {
  account_id   = "${var.service_name}-runtime"
  display_name = "CreditFlow runtime service account"
}

resource "google_cloud_run_v2_service" "api" {
  name                = var.service_name
  location            = var.region
  deletion_protection = false
  ingress             = "INGRESS_TRAFFIC_ALL"

  labels = local.labels

  template {
    service_account = google_service_account.runtime.email
    timeout         = "${var.request_timeout_seconds}s"
    labels          = local.labels

    scaling {
      min_instance_count = var.min_instances
      max_instance_count = var.max_instances
    }

    containers {
      image = var.api_image

      ports {
        container_port = 8000
      }

      dynamic "env" {
        for_each = local.backend_runtime_env
        content {
          name  = env.key
          value = env.value
        }
      }

      env {
        name  = "CONFIG_PATH"
        value = "/workspace/config.yaml"
      }

      resources {
        limits = {
          cpu    = var.cpu
          memory = var.memory
        }
      }
    }

    max_instance_request_concurrency = var.max_concurrency
  }
}
