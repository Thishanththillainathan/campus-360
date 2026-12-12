import { Compass } from "lucide-react";
import { Link } from "react-router-dom";

export function BrandMark({ to = "/" }: { to?: string }) {
  return (
    <Link to={to} className="inline-flex items-center gap-2.5 rounded-lg py-1">
      <span
        aria-hidden="true"
        className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-white"
      >
        <Compass className="h-4 w-4" />
      </span>
      <span className="font-serif text-xl font-semibold tracking-tight text-ink">
        CAMPUS 360
      </span>
    </Link>
  );
}
