import { useState } from "react";
import { ChevronDown, ChevronRight, Copy, Check } from "lucide-react";
import { cn } from "../lib/utils";

interface CommandExecution {
  command: string;
  output: string;
}

interface SubdomainData {
  [key: string]: CommandExecution[] | any;
}

interface TreeNodeProps {
  subdomain: SubdomainData;
  level: number;
  isLast?: boolean;
  parentLines?: boolean[];
}

const TreeNode = ({ subdomain, level, isLast = false, parentLines = [] }: TreeNodeProps) => {
  const [isExpanded, setIsExpanded] = useState(true);
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);
  const [expandedOutputs, setExpandedOutputs] = useState<Set<number>>(new Set());
  
  const levelKey = `level_${level}_executed_commands`;
  const commands = subdomain[levelKey] as CommandExecution[];
  
  if (!commands || commands.length === 0) return null;

  const hasNextLevel = subdomain[`level_${level + 1}_executed_commands`]?.length > 0;
  const OUTPUT_PREVIEW_LENGTH = 500; // Show first 500 chars

  const handleCopy = async (text: string, index: number) => {
    await navigator.clipboard.writeText(text);
    setCopiedIndex(index);
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  const toggleOutputExpansion = (index: number) => {
    setExpandedOutputs(prev => {
      const newSet = new Set(prev);
      if (newSet.has(index)) {
        newSet.delete(index);
      } else {
        newSet.add(index);
      }
      return newSet;
    });
  };

  return (
    <div className="relative">
      {commands.map((cmdObj, idx) => {
        const isLastCmd = idx === commands.length - 1;
        
        return (
          <div key={`lvl${level}-${idx}`} className="relative">
            {/* Tree connector lines */}
            <div className="absolute left-0 top-0 bottom-0 flex">
              {parentLines.map((shouldShow, i) => (
                <div key={i} className="w-6 relative">
                  {shouldShow && (
                    <div className="absolute left-3 top-0 bottom-0 w-px bg-green-500" />
                  )}
                </div>
              ))}
              
              {/* Current level connector */}
              <div className="w-6 relative">
                {/* Vertical line */}
                {!isLastCmd && (
                  <div className="absolute left-3 top-0 bottom-0 w-px bg-green-500" />
                )}
                {/* Horizontal line */}
                <div className="absolute left-3 top-6 w-3 h-px bg-green-500" />
                {/* Corner for last item */}
                {isLastCmd && (
                 <div className="absolute left-3 top-0 h-6 w-px bg-green-500" />

                )}
              </div>
            </div>

            {/* Command content */}
            <div 
              className={cn(
                "ml-[calc(var(--indent)*1.5rem)] mb-4 bg-terminal-surface border border-terminal-border rounded-lg overflow-hidden transition-all duration-200 hover:border-terminal-accent/50",
                isExpanded && "shadow-lg shadow-terminal-glow/5"
              )}
              style={{ "--indent": parentLines.length + 1 } as React.CSSProperties}
            >
              {/* Command header */}
              <button
                onClick={() => setIsExpanded(!isExpanded)}
                className="w-full flex items-center gap-2 p-3 bg-terminal-bg/50 hover:bg-terminal-bg transition-colors"
              >
                {isExpanded ? (
                  <ChevronDown className="w-4 h-4 text-terminal-accent flex-shrink-0" />
                ) : (
                  <ChevronRight className="w-4 h-4 text-terminal-accent flex-shrink-0" />
                )}
                <span className="text-terminal-accent font-mono text-xs font-semibold flex-shrink-0 bg-terminal-border/30 px-2 py-0.5 rounded">
                  Level {level}
                </span>
                <span className="text-terminal-command font-mono text-sm flex-shrink-0">
                  {"$".repeat(level + 1)}
                </span>
                <code className="text-terminal-command font-mono text-sm flex-1 text-left truncate">
                  {cmdObj.command}
                </code>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    handleCopy(cmdObj.output, idx);
                  }}
                  className="flex items-center gap-1 px-2 py-1 text-xs text-terminal-text hover:text-terminal-accent hover:bg-terminal-border/30 rounded transition-colors flex-shrink-0"
                >
                  {copiedIndex === idx ? (
                    <>
                      <Check className="w-3 h-3" />
                      <span>Copied</span>
                    </>
                  ) : (
                    <>
                      <Copy className="w-3 h-3" />
                      <span>Copy</span>
                    </>
                  )}
                </button>
              </button>

              {/* Command output */}
              {isExpanded && (
                <div className="p-4 bg-terminal-bg animate-in slide-in-from-top-2 duration-200">
                  {cmdObj.output && cmdObj.output.length > OUTPUT_PREVIEW_LENGTH ? (
                    <div className="space-y-2">
                      <pre className="whitespace-pre-wrap text-white font-mono text-xs leading-relaxed overflow-x-auto">
                        {expandedOutputs.has(idx) 
                          ? cmdObj.output 
                          : `${cmdObj.output.substring(0, OUTPUT_PREVIEW_LENGTH)}...`}
                      </pre>
                      <button
                        onClick={() => toggleOutputExpansion(idx)}
                        className="text-blue-400 hover:text-blue-300 text-xs underline flex items-center gap-1 transition-colors"
                      >
                        {expandedOutputs.has(idx) ? (
                          <>▲ Show Less (hiding {cmdObj.output.length - OUTPUT_PREVIEW_LENGTH} chars)</>
                        ) : (
                          <>▼ See Full Output ({cmdObj.output.length - OUTPUT_PREVIEW_LENGTH} more chars)</>
                        )}
                      </button>
                    </div>
                  ) : (
                    <pre className="whitespace-pre-wrap text-white font-mono text-xs leading-relaxed overflow-x-auto">
                      {cmdObj.output}
                    </pre>
                  )}
                </div>
              )}
            </div>

            {/* Render next level AFTER last command, not as its child */}
          </div>
        );
      })}
      
      {/* Render next level as sibling, not nested in last command */}
      {hasNextLevel && (
        <TreeNode
          subdomain={subdomain}
          level={level + 1}
          isLast={false}
          parentLines={[...parentLines, false]}
        />
      )}
    </div>
  );
};

interface TreeCommandViewerProps {
  subdomain: SubdomainData;
}

export const TreeCommandViewer = ({ subdomain }: TreeCommandViewerProps) => {
  return (
    <div className="bg-terminal-bg rounded-xl p-6 font-mono text-sm max-h-[600px] overflow-y-auto border border-blue-500">
      <div className="mb-4 flex items-center gap-2 pb-4 border-b border-green-500">
        <div className="flex gap-1.5">
          <div className="w-3 h-3 rounded-full bg-red-500/80" />
          <div className="w-3 h-3 rounded-full bg-yellow-500/80" />
          <div className="w-3 h-3 rounded-full bg-green-500/80" />
        </div>
        <span className="text-terminal-text text-xs ml-2">Command Execution Tree</span>
      </div>
      
      {/* Render all levels starting from 0 (initial nmap/ffuf) */}
      <TreeNode subdomain={subdomain} level={0} parentLines={[]} />
    </div>
  );
};
