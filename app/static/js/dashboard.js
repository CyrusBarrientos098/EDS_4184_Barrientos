document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-chart]").forEach((element) => {
    try {
      const figure = JSON.parse(element.dataset.chart);
      Plotly.newPlot(element, figure.data, figure.layout, {
        responsive: true,
        displaylogo: false,
        modeBarButtonsToRemove: ["lasso2d", "select2d"],
      });
    } catch (error) {
      element.innerHTML = '<p class="chart-error">This chart could not be rendered.</p>';
      console.error("WINDMETRICS chart error", error);
    }
  });
});
