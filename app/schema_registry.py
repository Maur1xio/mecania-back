from typing import Dict, List, Optional


class TableSchema:
    def __init__(self, name: str, columns: List[str], has_tenant_id: bool):
        self.name = name
        self.columns = columns
        self.has_tenant_id = has_tenant_id


class JoinPath:
    def __init__(self, from_table: str, to_table: str, on: str):
        self.from_table = from_table
        self.to_table = to_table
        self.on = on  # SQL ON clause snippet


class SchemaRegistry:
    def __init__(self):
        self.tables: Dict[str, TableSchema] = {}
        self.joins: Dict[str, List[JoinPath]] = {}

    def add_table(self, name: str, columns: List[str], has_tenant_id: bool):
        self.tables[name] = TableSchema(name, columns, has_tenant_id)

    def add_join(self, from_table: str, to_table: str, on: str):
        self.joins.setdefault(from_table, []).append(JoinPath(from_table, to_table, on))

    def get_table(self, name: str) -> Optional[TableSchema]:
        return self.tables.get(name)

    def is_known_table(self, name: str) -> bool:
        return name in self.tables

    def get_joins_from(self, table: str) -> List[JoinPath]:
        return self.joins.get(table, [])


registry = SchemaRegistry()

# Add tables (ampliado con el esquema completo)
registry.add_table("machines", [
    "id","created_at","updated_at","last_maintenance_date","maintenance_interval_days","next_maintenance_date","name","production_line_id","serial_number","manufacturer","model","power_consumption","type","status","tenant_id"
], has_tenant_id=True)
registry.add_table("plants", [
    "id","created_at","updated_at","active","contact_person","email","phone","address","city","country","zip_code","name","tenant_id"
], has_tenant_id=True)
registry.add_table("production_lines", [
    "id","created_at","updated_at","max_units_per_day","units_per_hour","code","name","plant_id","status","tenant_id"
], has_tenant_id=True)
registry.add_table("work_orders", [
    "id","created_at","updated_at","conclusions","description","real_end","real_start","machine_id","max_technicians","dynamic_plan_id","scheduled_date","scheduled_duration_hours","scheduled_start_time","status","dynamic_task_id","tenant_id","title","work_order_id"
], has_tenant_id=True)
registry.add_table("inventory_items", [
    "id","created_at","updated_at","area","brand","building","category","compatible_machines","item_condition","currency","current_stock","description","expiration_date","last_audit_date","last_restock_date","location_code","maximum_stock","minimum_stock","model","name","part_number","plant_id","sku","status","sub_category","supplier_code","supplier_contact","supplier_email","supplier_name","supplier_phone","tenant_id","unit_cost","unit_of_measure","zone"
], has_tenant_id=True)
registry.add_table("stock_movements", [
    "id","created_at","updated_at","comments","inventory_item_id","location","machine_id","movement_date","new_stock","operation_type","plant_id","previous_stock","quantity","reason","reference","sku","tenant_id","total_cost","unit_cost","user_id","user_name"
], has_tenant_id=True)
registry.add_table("metric_readings", [
    "id","machine_id","measured_at","metric_id","tenant_id","value","machine_metrics_id"
], has_tenant_id=True)
registry.add_table("machine_metrics", [
    "id","created_at","updated_at","machine_id","tenant_id"
], has_tenant_id=True)
registry.add_table("machine_metric_values", [
    "machine_metrics_id","value","measured_at","metric_id"
], has_tenant_id=False)
registry.add_table("dynamic_tasks", [
    "id","description","machine_id","name","status","triggered_at","plan_id"
], has_tenant_id=False)
registry.add_table("work_order_comments", [
    "id","author_user_id","commented_at","text","work_order_id"
], has_tenant_id=False)
registry.add_table("static_tasks", [
    "id","description","machine_id","name","item_id"
], has_tenant_id=False)

# Nuevas tablas del esquema
registry.add_table("dynamic_maintenance_plans", [
    "metric_definition_id","threshold_value","id"
], has_tenant_id=False)
registry.add_table("dynamic_task_skills", [
    "my_row_id","task_id","skill_id"
], has_tenant_id=False)
registry.add_table("maintenance_plans", [
    "plan_type","id","created_at","updated_at","name","end_date","start_date","status","tenant_id"
], has_tenant_id=True)
registry.add_table("metric_definitions", [
    "id","created_at","updated_at","name","unit"
], has_tenant_id=False)
registry.add_table("plan_attributes", [
    "id","attribute_name","attribute_value","plan_id"
], has_tenant_id=False)
registry.add_table("plans", [
    "id","created_at","updated_at","cost","description","is_active","name"
], has_tenant_id=False)
registry.add_table("roles", [
    "id","name"
], has_tenant_id=False)
registry.add_table("skills", [
    "id","created_at","updated_at","category","description","name","status","tenant_id"
], has_tenant_id=True)
registry.add_table("static_maintenance_plans", [
    "cycle_period_days","duration_days","production_line_id","id"
], has_tenant_id=False)
registry.add_table("static_plan_items", [
    "id","day_index","plan_id"
], has_tenant_id=False)
registry.add_table("static_task_skills", [
    "my_row_id","task_id","skill_id"
], has_tenant_id=False)
registry.add_table("stock_reservations", [
    "id","created_at","updated_at","available_quantity","description","expiration_date","inventory_item_id","reference","release_date","reservation_date","reservation_type","reserved_quantity","sku","status","tenant_id","user_id","user_name"
], has_tenant_id=True)
registry.add_table("subscriptions", [
    "id","created_at","updated_at","auto_renew","expires_at","plan_id","status","subscribed_at","tenant_id"
], has_tenant_id=True)
registry.add_table("technician_skills", [
    "my_row_id","technician_id","value"
], has_tenant_id=False)
registry.add_table("technicians", [
    "id","created_at","updated_at","current_status","email","first_name","iam_user_id","last_name","phone","shift","tenant_id","username","supervisor_id"
], has_tenant_id=True)
registry.add_table("tenants", [
    "id","created_at","updated_at","active","address","city","code","commercial_name","country","email","legal_name","phone","ruc","website"
], has_tenant_id=False)
registry.add_table("user_roles", [
    "user_id","role_id"
], has_tenant_id=False)
registry.add_table("users", [
    "id","created_at","updated_at","active","email","first_name","last_name","password","tenant_id","username"
], has_tenant_id=True)
registry.add_table("work_order_materials", [
    "id","final_qty","inventory_item_id","item_name","item_sku","requested_qty","work_order_id"
], has_tenant_id=False)
registry.add_table("work_order_photos", [
    "id","author_user_id","uploaded_at","url","work_order_id"
], has_tenant_id=False)
registry.add_table("work_order_required_skills", [
    "my_row_id","work_order_id","value"
], has_tenant_id=False)
registry.add_table("work_order_technicians", [
    "id","joined_at","role","status","technician_id_ref","withdrawal_reason","withdrawn_at","work_order_id"
], has_tenant_id=False)

# Join paths to enforce tenant
registry.add_join("work_order_comments", "work_orders", "work_orders.id = work_order_comments.work_order_id")
registry.add_join("dynamic_tasks", "machines", "machines.id = dynamic_tasks.machine_id")
registry.add_join("static_tasks", "machines", "machines.id = static_tasks.machine_id")
registry.add_join("machine_metric_values", "machine_metrics", "machine_metrics.id = machine_metric_values.machine_metrics_id")

# Relaciones adicionales
registry.add_join("production_lines", "plants", "plants.id = production_lines.plant_id")
registry.add_join("machines", "production_lines", "production_lines.id = machines.production_line_id")
registry.add_join("inventory_items", "plants", "plants.id = inventory_items.plant_id")
registry.add_join("stock_movements", "inventory_items", "inventory_items.id = stock_movements.inventory_item_id")
registry.add_join("stock_movements", "machines", "machines.id = stock_movements.machine_id")
registry.add_join("stock_movements", "plants", "plants.id = stock_movements.plant_id")
registry.add_join("stock_reservations", "inventory_items", "inventory_items.id = stock_reservations.inventory_item_id")
registry.add_join("technician_skills", "technicians", "technicians.id = technician_skills.technician_id")
registry.add_join("user_roles", "users", "users.id = user_roles.user_id")
registry.add_join("work_order_materials", "work_orders", "work_orders.id = work_order_materials.work_order_id")
registry.add_join("work_order_photos", "work_orders", "work_orders.id = work_order_photos.work_order_id")
registry.add_join("work_order_required_skills", "work_orders", "work_orders.id = work_order_required_skills.work_order_id")
registry.add_join("work_order_technicians", "work_orders", "work_orders.id = work_order_technicians.work_order_id")
registry.add_join("metric_readings", "machine_metrics", "machine_metrics.id = metric_readings.machine_metrics_id")
registry.add_join("metric_readings", "machines", "machines.id = metric_readings.machine_id")
registry.add_join("dynamic_task_skills", "dynamic_tasks", "dynamic_tasks.id = dynamic_task_skills.task_id")
registry.add_join("dynamic_tasks", "dynamic_maintenance_plans", "dynamic_maintenance_plans.id = dynamic_tasks.plan_id")
registry.add_join("static_plan_items", "static_maintenance_plans", "static_maintenance_plans.id = static_plan_items.plan_id")
registry.add_join("static_maintenance_plans", "production_lines", "production_lines.id = static_maintenance_plans.production_line_id")
registry.add_join("static_task_skills", "static_tasks", "static_tasks.id = static_task_skills.task_id")


