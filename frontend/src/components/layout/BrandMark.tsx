import { Link } from "react-router-dom";

export function BrandMark({ to = "/" }: { to?: string }) {
  return (
    <Link to={to} className="inline-flex shrink-0 items-center rounded-lg py-0.5">
      <img
        src="/campus360-logo.png"
        alt="CAMPUS 360"
        className="h-9 w-auto object-contain sm:h-10"
      />
      <span className="sr-only">CAMPUS 360</span>
    </Link>
  );
}
