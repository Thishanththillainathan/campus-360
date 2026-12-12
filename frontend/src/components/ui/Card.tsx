import type { ReactNode } from "react";

interface CardProps {
  children: ReactNode;
  className?: string;
}

export function Card({ children, className = "" }: CardProps) {
  return (
    <div
      className={`rounded-card border border-border bg-bg p-5 shadow-[0_1px_2px_rgba(20,33,27,0.03)] ${className}`}
    >
      {children}
    </div>
  );
}
