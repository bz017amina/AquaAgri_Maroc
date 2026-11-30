terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

locals {
  cfg = yamldecode(file("${path.module}/config/${var.env}.yaml"))

  project_id = local.cfg.project_id
  region     = local.cfg.region

  bronze_bucket_name = local.cfg.storage.bronze_bucket_name
  versioning_enabled = local.cfg.storage.versioning_enabled
  force_destroy      = local.cfg.storage.force_destroy

  bq_raw_dataset   = local.cfg.bigquery.datasets.raw
  bq_stg_dataset   = local.cfg.bigquery.datasets.stg
  bq_marts_dataset = local.cfg.bigquery.datasets.marts

  composer_sa_id           = local.cfg.iam.composer_sa_id
  composer_sa_display_name = local.cfg.iam.composer_sa_display_name

  composer_name             = local.cfg.composer.name
  composer_environment_size = local.cfg.composer.environment_size
  composer_image_version    = local.cfg.composer.image_version
  composer_pypi_packages    = local.cfg.composer.pypi_packages
  ckan_api_url              = local.cfg.ckan.api_url
}

provider "google" {
  project = local.project_id
  region  = local.region
}

resource "google_storage_bucket" "bronze" {
  name                        = local.bronze_bucket_name
  location                    = local.region
  uniform_bucket_level_access = true
  force_destroy               = local.force_destroy

  versioning {
    enabled = local.versioning_enabled
  }
}

resource "google_bigquery_dataset" "raw" {
  dataset_id = local.bq_raw_dataset
  location   = local.region
}

resource "google_bigquery_dataset" "stg" {
  dataset_id = local.bq_stg_dataset
  location   = local.region
}

resource "google_bigquery_dataset" "marts" {
  dataset_id = local.bq_marts_dataset
  location   = local.region
}

resource "google_service_account" "composer_sa" {
  account_id   = local.composer_sa_id
  display_name = local.composer_sa_display_name
}

resource "google_project_iam_member" "composer_worker" {
  project = local.project_id
  role    = "roles/composer.worker"
  member  = "serviceAccount:${google_service_account.composer_sa.email}"
}

resource "google_project_iam_member" "bq_job_user" {
  project = local.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.composer_sa.email}"
}

resource "google_storage_bucket_iam_member" "bronze_admin" {
  bucket = google_storage_bucket.bronze.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.composer_sa.email}"
}

resource "google_bigquery_dataset_iam_member" "raw_editor" {
  dataset_id = google_bigquery_dataset.raw.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:${google_service_account.composer_sa.email}"
}

resource "google_bigquery_dataset_iam_member" "stg_editor" {
  dataset_id = google_bigquery_dataset.stg.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:${google_service_account.composer_sa.email}"
}

resource "google_bigquery_dataset_iam_member" "marts_editor" {
  dataset_id = google_bigquery_dataset.marts.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:${google_service_account.composer_sa.email}"
}

resource "google_composer_environment" "aquaagri_env" {
  name   = local.composer_name
  region = local.region

  config {
    environment_size = local.composer_environment_size

    software_config {
      image_version = local.composer_image_version
      pypi_packages = local.composer_pypi_packages
      env_variables = {
        AQUAAGRI_PROJECT       = local.project_id
        AQUAAGRI_BRONZE_BUCKET = google_storage_bucket.bronze.name
        CKAN_URL               = local.ckan_api_url
      }
    }

    node_config {
      service_account = google_service_account.composer_sa.email
    }
  }

  depends_on = [
    google_project_iam_member.composer_worker,
    google_project_iam_member.bq_job_user
  ]
}