# modules/gpu-training-pool/outputs.tf
#
# What a caller gets back -- the "return value" in Session 7.3's function
# analogy. Deliberately includes the resolved tags, not just the pool ID,
# so a caller (or a CI check) can confirm what actually got tagged
# without needing to go read this module's own resource block.

output "node_pool_id" {
  description = "The provisioned GPU node pool's ID."
  value       = cloud_gpu_node_pool.this.id
}

output "pool_name" {
  description = "The resolved, convention-based name this pool was created with."
  value       = local.pool_name
}

output "resolved_tags" {
  description = "The full set of tags actually applied -- mandatory cost-attribution tags merged with any caller-supplied extra_tags."
  value       = local.resolved_tags
}

output "capacity_type" {
  description = "Echoes back whether this pool is spot or on-demand, for anything downstream that needs to reason about preemption risk."
  value       = var.capacity_type
}
