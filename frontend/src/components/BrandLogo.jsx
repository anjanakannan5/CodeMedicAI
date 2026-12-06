export default function BrandLogo({ size = 38, onClick, subtitle = "Confidential Python Debugging & Repair" }) {
  return (
    <div
      className={`brand ${onClick ? "brand-clickable" : ""}`}
      onClick={onClick}
      role={onClick ? "button" : undefined}
      tabIndex={onClick ? 0 : undefined}
      onKeyDown={onClick ? (e) => e.key === "Enter" && onClick() : undefined}
    >
      <svg
        width={size}
        height={size}
        viewBox="0 0 64 64"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="brand-svg"
      >
        <rect width="64" height="64" rx="15" fill="#0B1A28" />
        <path
          d="M21 21L10.5 32L21 43"
          stroke="#10A362"
          strokeWidth="5.2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M43 21L53.5 32L43 43"
          stroke="#10A362"
          strokeWidth="5.2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M18.5 32H25L29 21.5L34.5 43.5L39 32H45.5"
          stroke="#F25C3B"
          strokeWidth="4.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <div className="brand-wordmark">
        <div className="brand-title">
          <span className="wm-code">Code</span>
          <span className="wm-medic">Medic</span>
          <span className="wm-ai"> AI</span>
        </div>
        {subtitle && <div className="brand-sub">{subtitle}</div>}
      </div>
    </div>
  );
}
