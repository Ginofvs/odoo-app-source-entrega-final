    /** @odoo-module */

    import { Component, onWillStart, useRef, onMounted } from "@odoo/owl";
    import { loadJS, loadCSS } from "@web/core/assets";

    export class LeafletMapRenderer extends Component {
        static template = "leaflet_map.MapRenderer";
        static props = {};

        setup() {
            this.root = useRef('map');
            this.state = {
                users: [],
                selectedUser: "0",  // 🌍 "Todos los Usuarios" por defecto
                selectedDate: "",  // 📆 Fecha seleccionada
                hasRendered: false // 🔥 Evita renderizados dobles
            };
            this.partners = [];

            onWillStart(async () => {
                await loadCSS("https://unpkg.com/leaflet@1.9.4/dist/leaflet.css");
                await loadJS("https://unpkg.com/leaflet@1.9.4/dist/leaflet.js");

                if (!this.state.hasRendered) {  
                    await this.fetchUsers();
                    await this.fetchPartners();
                    this.state.hasRendered = true;
                }
            });

            onMounted(() => {
                if (!this.map) {  
                    this.map = L.map(this.root.el).setView([37.7749, -122.4194], 5);

                    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
                        maxZoom: 19,
                        attribution: '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                    }).addTo(this.map);

                    this.addMarkers();
                }
            });
        }

        // 🔹 Obtener usuarios desde Odoo
        async fetchUsers() {
            try {
                console.log("Intentando obtener usuarios desde Odoo...");

                const response = await fetch("/web/dataset/call_kw", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        jsonrpc: "2.0",
                        method: "call",
                        params: {
                            model: "res.users",
                            method: "search_read",
                            args: [[], ["id", "name"]],
                            kwargs: {}
                        },
                        id: Math.floor(Math.random() * 1000)
                    }),
                });

                if (!response.ok) {
                    throw new Error(`HTTP error! Status: ${response.status}`);
                }

                const result = await response.json();
                console.log("Usuarios obtenidos de Odoo:", result);

                if (result.error) {
                    console.error("Error en la respuesta de Odoo:", result.error);
                    return [];
                }

                if (result.result.length > 0) {
                    this.state.users = result.result;
                }

                return this.state.users;
            } catch (error) {
                console.error("Error obteniendo usuarios:", error);
                return [];
            }
        }

        // 🔹 Obtener clientes desde Odoo con filtro de usuario y fecha de pago
        async fetchPartners() {
            let domain = [['loan_id', '!=', false]]; // 🔹 Verificamos que tenga un préstamo asociado
        
            if (this.state.selectedUser !== "0") {
                domain.push(['loan_id.partner_salesperson.user_id', '=', parseInt(this.state.selectedUser)]);
            }
        
            if (this.state.selectedDate) {
                domain.push(['payment_date', '=', this.state.selectedDate]);  
            }
        
            try {
                console.log("🔍 Ejecutando búsqueda de pagos programados con el dominio:", domain);
        
                const response = await fetch("/web/dataset/call_kw", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        jsonrpc: "2.0",
                        method: "call",
                        params: {
                            model: "loan.payment",
                            method: "search_read",
                            args: [domain, ["loan_id", "payment_date"]],
                            kwargs: {}
                        },
                        id: Math.floor(Math.random() * 1000)
                    }),
                });
        
                if (!response.ok) {
                    throw new Error(`HTTP error! Status: ${response.status}`);
                }
        
                const result = await response.json();
                console.log("✅ Pagos filtrados obtenidos de Odoo:", result);
        
                if (result.error) {
                    console.error("❌ Error en la consulta a loan.payment:", result.error);
                    alert(`Error en Odoo: ${result.error.message}`);
                    return [];
                }
        
                // 🔹 Extraemos los `loan_id` para luego buscar los `partner_id`
                let loanIds = result.result
                    .map(payment => payment.loan_id[0]) // 🔹 Extrae solo el primer elemento (ID)
                    .filter(id => id); // 🔹 Filtra valores nulos o vacíos

                if (loanIds.length === 0) {
                    console.warn("⚠️ No hay préstamos asociados a pagos en esta fecha.");
                    this.partners = []; // Asegura que this.partners se vacía si no hay datos
                    if (this.map) {
                        this.clearMap(); // 🔥 Limpia los marcadores si no hay préstamos
                        }
                    return this.partners;
                    }
                    
        
                // 🔹 Segunda consulta para obtener los `partner_id` y coordenadas de `loan.management`
                console.log("🔍 Buscando coordenadas de los préstamos:", loanIds);
        
                const partnerResponse = await fetch("/web/dataset/call_kw", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        jsonrpc: "2.0",
                        method: "call",
                        params: {
                            model: "loan.management",  // ✅ Se corrigió el nombre del modelo
                            method: "search_read",
                            args: [
                                [['id', 'in', loanIds], ['loan_status', '=', 'pending']],  // 🔥 Se añadió el filtro por estado del préstamo
                                ["partner_id", "partner_latitude", "partner_longitude","payment_period","name"]
                            ],
                            kwargs: {}
                        },
                        id: Math.floor(Math.random() * 1000)
                    }),
                });
                
        
                if (!partnerResponse.ok) {
                    throw new Error(`HTTP error! Status: ${partnerResponse.status}`);
                }
        
                const partnerResult = await partnerResponse.json();
                console.log("✅ Préstamos con coordenadas obtenidos de Odoo:", partnerResult);
        
                if (partnerResult.error) {
                    console.error("❌ Error en la consulta a loan.management:", partnerResult.error);
                    alert(`Error en Odoo: ${partnerResult.error.message}`);
                    return [];
                }
        
                // 🔹 Asociamos los préstamos con sus partners y coordenadas
                this.partners = partnerResult.result
                    .filter(loan => loan.partner_id)
                    .map(loan => ({
                        name: loan.partner_id[1],  // Nombre del cliente
                        partner_id: loan.partner_id[0],  // ID del cliente
                        loan_id: loan.id,  // ID del préstamo
                        loan_name:loan.name,  // Nombre del préstamo
                        loan_type: loan.payment_period, // 🔥 Agregar tipo de préstamo (daily/monthly)
                        partner_latitude: loan.partner_latitude || loan.partner_id[2] || null,
                        partner_longitude: loan.partner_longitude || loan.partner_id[3] || null
                    }))
                    .filter(partner => partner.partner_latitude && partner.partner_longitude);
            

                if (this.map) {
                    this.clearMap();
                    this.addMarkers();
                } else {
                    console.warn("⚠️ El mapa aún no está inicializado.");
                }

                return this.partners;
                
            } catch (error) {
                console.error("❌ Error obteniendo pagos programados:", error);
                alert("Hubo un problema al obtener los datos desde Odoo.");
                return [];
            }
        }    
        
        
        // 🔹 Agregar marcadores al mapa
        addMarkers() {
            if (this.partners.length > 0) {
                this.partners.forEach(partner => {
                    const { name, partner_id, loan_id, loan_name, partner_latitude, partner_longitude } = partner;
                    console.log(`Añadiendo marcador para: ${name} en [${partner_latitude}, ${partner_longitude}, ${loan_name}]`);
        
                    if (partner_latitude && partner_longitude) {
                        const marker = L.marker([partner_latitude, partner_longitude]).addTo(this.map);
                        
                        // 🔥 Popup con enlaces clickeables
                        const actionIdDaily = 175;  // ID real de "Gestionar Préstamos Diarios"
                        const actionIdMonthly = 173; // ID real de "Gestionar Préstamos Mensuales"
                        
                        const popupContent = `
                            <b>
                                <a href="/web#id=${partner.partner_id}&model=res.partner&view_type=form" target="_blank">
                                    ${partner.name}
                                </a>
                            </b>
                            <br>
                            <a href="/web#action=${partner.loan_type === "daily" ? actionIdDaily : actionIdMonthly}&id=${partner.loan_id}&model=loan.management&view_type=form&search_default_name=${partner.loan_name}" target="_blank">
                                ${partner.loan_name} (${partner.loan_type === "daily" ? "Diario" : "Mensual"})
                            </a>
                        `;

        
                        marker.bindPopup(popupContent);
                    }
                });
            } else {
                console.warn("No hay pagos programados.");
            }
        }

        // 🔹 Limpiar el mapa antes de actualizar
        clearMap() {
            if (!this.map) {
                console.warn("⚠️ Mapa no inicializado, no se puede limpiar.");
                return;
            }
        
            this.map.eachLayer(layer => {
                if (layer instanceof L.Marker) {
                    this.map.removeLayer(layer);
                }
            });
        
            console.log("🧹 Mapa limpiado correctamente.");
        }
        

        // 🔹 Filtrar clientes por usuario seleccionado
        async filterByUser(event) {
            this.state.selectedUser = event.target.value;
            console.log(`Filtrando clientes por usuario: ${this.state.selectedUser}`);
            await this.fetchPartners();
        }

        // 🔹 Filtrar clientes por fecha de pago seleccionada
        async filterByDate(event) {
            this.state.selectedDate = event.target.value;
            console.log(`🔍 Filtrando clientes por fecha de pago: ${this.state.selectedDate}`);
        
            await this.fetchPartners();
        
            // 🔥 Limpia el mapa antes de actualizar los marcadores
            if (this.map) {
                this.clearMap();
                this.addMarkers();
            }
        }
    }
