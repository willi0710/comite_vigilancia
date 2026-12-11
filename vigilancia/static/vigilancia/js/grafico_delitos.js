function mostrarGraficoDelitos(data, graficoDelitos, textoTitulo) {
    const hayComparativo = data.anio_anterior != null;
    
    const colores = {
        anterior: { barra: "#6c757d", texto: "#495057" },
        sinComparativo: { barra: "#0d6efd", texto: "#084298" },
        disminuye: { barra: "#198754", texto: "#146c43" },
        igual: { barra: "#ffc107", texto: "#664d03" },
        aumenta: { barra: "#dc3545", texto: "#b02a37" },
    };

    const titulo = document.createElement("h4");
    titulo.className = "fw-bold text-center titulo-grafico";
    titulo.textContent = textoTitulo;
    graficoDelitos.replaceChildren(titulo);

    for (const fila of data.tabla) {
        const anterior = Number(fila.valor_anterior ?? 0);
        const actual = Number(fila.valor_actual ?? 0);
        const mayor = Math.max(anterior, actual);
        const paso = 10 ** Math.max(1, Math.floor(Math.log10(Math.max(1, mayor))) - 1);
        const maximo = mayor <= 5 ? 5 : Math.ceil(mayor / paso) * paso;
        let colorActual = colores.sinComparativo;

        if (hayComparativo) {
            if (actual < anterior) {
                colorActual = colores.disminuye;
            } else if (actual === anterior) {
                colorActual = colores.igual;
            } else {
                colorActual = colores.aumenta;
            }
        }

        const series = [
            { anio: data.anio_actual, cantidad: actual, color: colorActual },
        ];

        if (hayComparativo) {
            series.unshift({
                anio: data.anio_anterior,
                cantidad: anterior,
                color: colores.anterior,
            });
        }

        const grupo = document.createElement("div");
        grupo.className = "grupo-delito";

        const nombre = document.createElement("div");
        nombre.className = "fw-bold small lh-1 mb-1";
        nombre.textContent = fila.tipo;
        grupo.append(nombre);

        for (const { anio, cantidad, color } of series) {
            const renglon = document.createElement("div");
            renglon.className = "d-flex align-items-center gap-2";

            const etiqueta = document.createElement("span");
            etiqueta.className = "small lh-1 text-nowrap";
            etiqueta.style.minWidth = "6rem";
            etiqueta.style.color = color.texto;
            etiqueta.textContent = `${anio}: ${cantidad}`;

            const pista = document.createElement("div");
            pista.className = "progress flex-grow-1";
            pista.style.height = "8px";
            pista.setAttribute("aria-hidden", "true");

            const barra = document.createElement("div");
            barra.className = "progress-bar";
            barra.style.backgroundColor = color.barra;
            barra.style.width = `${cantidad / maximo * 100}%`;

            pista.append(barra);

            if (hayComparativo && anio === data.anio_actual && cantidad === 0) {
            pista.style.boxShadow = `inset 0 0 0 2px ${color.barra}`;
            }

            renglon.append(etiqueta, pista);
            grupo.append(renglon);
        }

        graficoDelitos.append(grupo);
    }
}