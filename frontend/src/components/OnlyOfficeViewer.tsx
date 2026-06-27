import { useEffect, useRef, useState } from "react";

import type { OnlyOfficeConfigResponse } from "../api/client";

declare global {
  interface Window {
    DocsAPI?: {
      DocEditor: new (elementId: string, config: Record<string, unknown>) => { destroyEditor?: () => void };
    };
  }
}

type OnlyOfficeViewerProps = {
  config: OnlyOfficeConfigResponse;
};

const loadedScripts = new Map<string, Promise<void>>();

function loadScript(src: string) {
  if (!loadedScripts.has(src)) {
    loadedScripts.set(
      src,
      new Promise((resolve, reject) => {
        const script = document.createElement("script");
        script.src = src;
        script.async = true;
        script.onload = () => resolve();
        script.onerror = () => reject(new Error("ONLYOFFICE 服务暂不可用，请检查 Document Server 是否启动"));
        document.body.appendChild(script);
      })
    );
  }
  return loadedScripts.get(src)!;
}

export function OnlyOfficeViewer({ config }: OnlyOfficeViewerProps) {
  const editorRef = useRef<{ destroyEditor?: () => void } | null>(null);
  const elementIdRef = useRef(`onlyoffice-editor-${Math.random().toString(36).slice(2)}`);
  const [error, setError] = useState("");

  useEffect(() => {
    let disposed = false;
    setError("");
    loadScript(config.api_url)
      .then(() => {
        if (disposed) return;
        if (!window.DocsAPI?.DocEditor) {
          throw new Error("ONLYOFFICE 服务暂不可用，请检查 Document Server 是否启动");
        }
        editorRef.current?.destroyEditor?.();
        editorRef.current = new window.DocsAPI.DocEditor(elementIdRef.current, {
          ...config.config,
          width: "100%",
          height: "650px"
        });
      })
      .catch((err: Error) => {
        if (!disposed) setError(err.message || "ONLYOFFICE 服务暂不可用，请检查 Document Server 是否启动");
      });

    return () => {
      disposed = true;
      editorRef.current?.destroyEditor?.();
      editorRef.current = null;
    };
  }, [config]);

  if (error) {
    return <div className="panel error-text">{error}</div>;
  }

  return <div id={elementIdRef.current} className="onlyoffice-frame" />;
}
