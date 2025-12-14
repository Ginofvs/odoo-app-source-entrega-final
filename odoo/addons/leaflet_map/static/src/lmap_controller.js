/** @odoo-module */

import { Component, useState, onWillStart } from "@odoo/owl";
import { standardViewProps } from "@web/views/standard_view_props";
import { LeafletMapRenderer } from "./lmap_renderer";
import { Layout } from "@web/search/layout";

export class LeafletMapController extends Component {
    static template = "leaflet_map.MapView";
    static components = { LeafletMapRenderer, Layout };
    static props = { ...standardViewProps };

    setup() {
        this.state = useState({ selectedUser: "0", users: [] });

        onWillStart(async () => {
            const users = await this.fetchUsers();
            this.state.users.push(...users); // Asegurar que OWL detecta el cambio
        });
    }

    async fetchUsers() {
        try {
            const response = await this.env.services.rpc({
                model: "res.users",
                method: "search_read",
                args: [[], ["id", "name"]],
            });
            console.log("Usuarios cargados:", response);
            return response || [];
        } catch (error) {
            console.error("Error obteniendo usuarios:", error);
            return [];
        }
    }

    filterByUser(event) {
        this.state.selectedUser = event.target.value;
    }
}
