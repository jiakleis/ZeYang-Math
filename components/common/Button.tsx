import type { ButtonHTMLAttributes, ReactNode } from "react";
export function Button({ children, kind="primary", ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { children: ReactNode; kind?: string }) { return <button className={`btn ${kind}`} {...props}>{children}</button>; }
