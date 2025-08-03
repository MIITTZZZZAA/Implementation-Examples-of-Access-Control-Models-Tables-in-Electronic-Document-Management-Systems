declare module 'mermaid' {
    const mermaid: {
        initialize: (config: any) => void;
        render: (
          id: string,
          txt: string,
          cb: (svgCode: string, bindFunctions: any) => void,
          container?: Element
        ) => void;
        mermaidAPI: any;
      };
      export default mermaid;
  }