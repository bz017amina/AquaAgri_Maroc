output "bronze_bucket_url" {
  value = google_storage_bucket.bronze.url
}

output "composer_sa_email" {
  value = google_service_account.composer_sa.email
}

output "composer_airflow_uri" {
  value = google_composer_environment.aquaagri_env.config[0].airflow_uri
}