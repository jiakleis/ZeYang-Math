export function StatusTag({children,tone="blue"}:{children:React.ReactNode;tone?:string}) { return <span className={`tag ${tone}`}>{children}</span>; }
