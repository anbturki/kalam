output "workflow_names" {
  value = { for key, workflow in cloudflare_workflow.jobs : key => workflow.workflow_name }
}

output "worker_name" {
  value = cloudflare_workers_script.workflows.script_name
}
