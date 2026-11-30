// One small line icon per field.

const PATHS = {
  legal_name: "M5 3h10l4 4v14H5zM14 3v5h5M8 12h8M8 16h8",
  hq_city: "M12 21s7-6.2 7-11a7 7 0 0 0-14 0c0 4.8 7 11 7 11zM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z",
  ceo: "M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c0-4 3.6-6 8-6s8 2 8 6",
  founded_year: "M4 6h16v15H4zM4 10h16M8 3v5M16 3v5",
  headcount_range: "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2.5 20c0-3.500 3-5.500 6.500-5.500s6.500 2 6.500 5.500M16 4.500a3.500 3.500 0 0 1 0 6.500M17.500 14.800c2.400.6 4 2.400 4 5.200",
  funding_total: "M12 3v18M16.500 7.500c-.8-1.500-2.500-2-4.500-2-2.500 0-4.200 1.200-4.200 3.200 0 4.800 9 2 9 6.600 0 2-2 3.200-4.600 3.200-2.200 0-4-.8-4.800-2.400",
};

PATHS.executives = "M8 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2 20c0-3.5 2.7-5.5 6-5.5s6 2 6 5.5M16 8h6M16 12h6M17 16h5";

PATHS.investors = "M3 21h18M5 21V10M19 21V10M9.5 21V10M14.5 21V10M3 10l9-6 9 6z";

const SVG = "http://www.w3.org/2000/svg";

export function fieldIcon(field) {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(SVG, "path");
  path.setAttribute("d", PATHS[field]);
  svg.append(path);
  return svg;
}
