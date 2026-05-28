"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function ManualPage() {
  const { id } = useParams<{ id: string }>();
  const [html, setHtml] = useState("");
  const [disclaimer, setDisclaimer] = useState("");

  useEffect(() => {
    api.getManual(id).then((d) => {
      setHtml(d.html);
      setDisclaimer(d.disclaimer);
    });
  }, [id]);

  return (
    <div>
      <Link href={`/units/${id}`}>← 返回单元</Link>
      <h1>自学手册</h1>
      <p className="disclaimer">{disclaimer}</p>
      <article className="card manual-body" dangerouslySetInnerHTML={{ __html: html }} />
      <Link href={`/units/${id}/exam`} className="btn">
        进入考试
      </Link>
    </div>
  );
}
