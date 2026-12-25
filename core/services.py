from .selectors import (
    get_catalog_stats,
    get_inventory_stats,
    get_critical_stocks,
    get_production_stats,
    get_active_production,
    get_material_stats,
    get_critical_materials,
    get_commerce_stats,
    get_recent_sales,
    get_best_sellers,
    get_order_stats,
    get_upcoming_orders,
    get_finance_stats,
    get_chart_data,
)


class DashboardService:

    @staticmethod
    def get_dashboard_data(include_finance=False):

        catalog = get_catalog_stats()

        inventory = get_inventory_stats()

        production = get_production_stats()

        materials = get_material_stats()

        commerce = get_commerce_stats()

        orders = get_order_stats()

        data = {
            "catalog": catalog,
            "inventory": inventory,
            "production": production,
            "materials": materials,
            "commerce": commerce,
            "orders": orders,

            # Compatibilidade com o dashboard atual

            "products_count": catalog["total_products"],

            "sales_count": commerce["sales_count"],

            "pending_orders": orders["pending_orders"],

            "stock_alerts": get_critical_stocks(),

            # Informações complementares

            "active_production": get_active_production(),

            "critical_materials": get_critical_materials(),

            "upcoming_orders": get_upcoming_orders(),
        }

        if include_finance:

            data.update({
                "finance": get_finance_stats(),
                "revenue": commerce["monthly_revenue"],
                "chart_data": get_chart_data(days=7),
                "recent_sales": get_recent_sales(),
                "best_sellers": get_best_sellers(),
            })

        else:

            data["commerce"] = {
                key: value
                for key, value in commerce.items()
                if key not in (
                    "monthly_revenue",
                    "average_ticket",
                )
            }

            data["materials"].pop(
                "material_inventory_value",
                None,
            )

        return data