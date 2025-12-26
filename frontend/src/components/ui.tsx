import { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, CSSProperties } from "react";

export function Card({ 
  children, 
  style,
  className = "" 
}: { 
  children: ReactNode;
  style?: CSSProperties;
  className?: string;
}) {
  return (
    <div className={`card ${className}`} style={style}>
      {children}
    </div>
  );
}

export function CardTitle({ 
  children, 
  style,
  className = "" 
}: { 
  children: ReactNode;
  style?: CSSProperties;
  className?: string;
}) {
  return (
    <h2 className={`card-title ${className}`} style={style}>
      {children}
    </h2>
  );
}

export function CardSubtitle({ 
  children, 
  style,
  className = "" 
}: { 
  children: ReactNode;
  style?: CSSProperties;
  className?: string;
}) {
  return (
    <p className={`card-subtitle ${className}`} style={style}>
      {children}
    </p>
  );
}

export function Button(
  props: ButtonHTMLAttributes<HTMLButtonElement> & { 
    variant?: "primary" | "ghost" | "danger";
  }
) {
  const { 
    variant = "primary", 
    className = "", 
    style,
    ...rest 
  } = props;
  
  const variantClass = variant === "ghost" ? "btn-ghost" : 
                      variant === "danger" ? "btn-danger" : 
                      "btn-primary";
  
  return (
    <button
      className={`btn ${variantClass} ${className}`}
      style={style}
      {...rest}
    />
  );
}

export function Input(
  props: InputHTMLAttributes<HTMLInputElement> & {
    style?: CSSProperties;
  }
) {
  const { className = "", style, ...rest } = props;
  return (
    <input 
      className={`input ${className}`} 
      style={style}
      {...rest} 
    />
  );
}

export function Label({ 
  children, 
  style,
  className = "" 
}: { 
  children: ReactNode;
  style?: CSSProperties;
  className?: string;
}) {
  return (
    <label className={`label ${className}`} style={style}>
      {children}
    </label>
  );
}

export function Badge({ 
  children, 
  style,
  className = "",
  variant = "default"
}: { 
  children: ReactNode;
  style?: CSSProperties;
  className?: string;
  variant?: "default" | "success" | "warning" | "danger";
}) {
  const variantClass = variant === "success" ? "badge-success" :
                      variant === "warning" ? "badge-warning" :
                      variant === "danger" ? "badge-danger" :
                      "badge-default";
  
  return (
    <span className={`badge ${variantClass} ${className}`} style={style}>
      {children}
    </span>
  );
}


