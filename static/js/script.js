document.addEventListener('DOMContentLoaded', () => {
    console.log("JavaScript cargado y listo.");

    const rdsForm = document.getElementById('rdsForm');
    
    if (rdsForm) {
        rdsForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            console.log("Enviando pedido a RDS...");

            const data = {
                cliente: document.getElementById('cliente').value,
                producto: document.getElementById('producto').value
            };

            try {
                const response = await fetch('/add_order', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(data)
                });

                const res = await response.json();
                console.log("Respuesta del servidor:", res);
                alert(res.message);
            } catch (error) {
                console.error("Error al conectar con Flask:", error);
                alert("Error crítico: No se pudo contactar con el servidor Flask.");
            }
        });
    }

    // Botones de DynamoDB
    document.querySelectorAll('.track-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const accion = btn.getAttribute('data-event');
            console.log("Enviando evento a DynamoDB:", accion);

            try {
                const response = await fetch('/log_event', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ usuario: 'User_Inacap', accion: accion })
                });
                const res = await response.json();
                document.getElementById('statusMsg').innerText = "Confirmado: " + accion;
            } catch (error) {
                console.error("Error en DynamoDB:", error);
            }
        });
    });
});