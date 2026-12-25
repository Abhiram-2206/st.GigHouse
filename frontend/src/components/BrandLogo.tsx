interface BrandLogoProps {
  size?: "sm" | "md" | "lg";
  showWordmark?: boolean;
  className?: string;
}

export function BrandMark({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 128 128"
      fill="none"
      aria-hidden="true"
      className={className}
    >
      <rect x="8" y="12" width="108" height="108" rx="30" fill="#B11226" />
      <path
        d="M36 68L62 42L88 68"
        stroke="#FFFFFF"
        strokeWidth="13"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M62 56V90"
        stroke="#FFFFFF"
        strokeWidth="13"
        strokeLinecap="round"
      />
      <rect
        x="97"
        y="5"
        width="22"
        height="22"
        rx="3"
        transform="rotate(45 108 16)"
        className="fill-[#1A1A1A] dark:fill-white"
      />
    </svg>
  );
}

export function BrandLogo({
  size = "md",
  showWordmark = true,
  className = "",
}: BrandLogoProps) {
  const iconClass =
    size === "sm" ? "h-7 w-7" : size === "lg" ? "h-12 w-12" : "h-8 w-8";
  const textClass =
    size === "sm"
      ? "text-base"
      : size === "lg"
      ? "text-2xl"
      : "text-lg";

  return (
    <span className={`inline-flex items-center gap-2 shrink-0 select-none ${className}`}>
      <BrandMark className={iconClass} />
      {showWordmark && (
        <span className={`font-extrabold tracking-tight text-foreground leading-none ${textClass}`}>
          st.<span className="text-[#B11226] dark:text-red-500">G</span>ig
          <span className="text-[#B11226] dark:text-red-500">H</span>ouse
        </span>
      )}
    </span>
  );
}
