import { useCallback, useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'

const PAGE_SIZE = 24

const CATEGORY_COLORS = {
  llm: 'bg-indigo-500/15 text-indigo-300 border-indigo-400/30',
  code: 'bg-sky-500/15 text-sky-300 border-sky-400/30',
  reasoning: 'bg-purple-500/15 text-purple-300 border-purple-400/30',
  agent: 'bg-amber-500/15 text-amber-300 border-amber-400/30',
  vision: 'bg-emerald-500/15 text-emerald-300 border-emerald-400/30',
  multimodal: 'bg-fuchsia-500/15 text-fuchsia-300 border-fuchsia-400/30',
  embedding: 'bg-teal-500/15 text-teal-300 border-teal-400/30',
  rerank: 'bg-cyan-500/15 text-cyan-300 border-cyan-400/30',
  asr: 'bg-rose-500/15 text-rose-300 border-rose-400/30',
  tts: 'bg-orange-500/15 text-orange-300 border-orange-400/30',
  safety: 'bg-red-500/15 text-red-300 border-red-400/30',
  domain: 'bg-lime-500/15 text-lime-300 border-lime-400/30',
  vietnamese: 'bg-yellow-500/15 text-yellow-300 border-yellow-400/30',
}

function Badge({ children, className = '' }) {
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md border text-[10px] font-label font-medium ${className}`}>
      {children}
    </span>
  )
}

function StatCard({ label, value, hint }) {
  return (
    <div className="rounded-xl border border-border/60 bg-surface-high/60 px-4 py-3">
      <div className="text-[10px] uppercase tracking-wider text-text-dim font-label">{label}</div>
      <div className="text-xl font-semibold mt-0.5">{value}</div>
      {hint ? <div className="text-[10px] text-text-dim mt-0.5">{hint}</div> : null}
    </div>
  )
}

function Field({ label, value }) {
  if (value === undefined || value === null || value === '' || (Array.isArray(value) && !value.length)) return null
  const display = Array.isArray(value) ? value.join(', ') : String(value)
  return (
    <div>
      <div className="text-[10px] uppercase tracking-wider text-text-dim font-label">{label}</div>
      <div className="text-xs mt-0.5 break-words">{display}</div>
    </div>
  )
}

function CopyButton({ text, label }) {
  const [copied, setCopied] = useState(false)
  return (
    <button
      onClick={() => {
        navigator.clipboard?.writeText(text).then(() => {
          setCopied(true)
          setTimeout(() => setCopied(false), 1200)
        })
      }}
      className="text-[10px] font-label px-2 py-1 rounded-md border border-border/60 text-text-dim hover:text-text hover:border-border transition-colors"
    >
      {copied ? '✓' : label}
    </button>
  )
}

export default function ModelRegistry() {
  const { t } = useTranslation()
  const [models, setModels] = useState([])
  const [total, setTotal] = useState(0)
  const [stats, setStats] = useState(null)
  const [categories, setCategories] = useState([])
  const [query, setQuery] = useState('')
  const [debouncedQuery, setDebouncedQuery] = useState('')
  const [category, setCategory] = useState('')
  const [capability, setCapability] = useState('')
  const [standard, setStandard] = useState('')
  const [sort, setSort] = useState('name')
  const [offset, setOffset] = useState(0)
  const [loading, setLoading] = useState(false)
  const [selected, setSelected] = useState(null)
  const [detail, setDetail] = useState(null)
  const [mcpManifest, setMcpManifest] = useState(null)
  const [showMcp, setShowMcp] = useState(false)

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedQuery(query.trim()), 300)
    return () => clearTimeout(timer)
  }, [query])

  const fetchModels = useCallback(async (nextOffset, append) => {
    setLoading(true)
    try {
      const params = new URLSearchParams({ sort, limit: String(PAGE_SIZE), offset: String(nextOffset) })
      if (debouncedQuery) params.set('query', debouncedQuery)
      if (category) params.set('category', category)
      if (capability) params.set('capability', capability)
      if (standard) params.set('standard', standard)
      const res = await fetch(`/api/models/registry?${params}`)
      const data = await res.json()
      setModels((prev) => (append ? [...prev, ...(data.models || [])] : data.models || []))
      setTotal(data.total || 0)
      if (data.stats) setStats(data.stats)
    } catch {
      if (!append) setModels([])
    } finally {
      setLoading(false)
    }
  }, [debouncedQuery, category, capability, standard, sort])

  useEffect(() => {
    setOffset(0)
    fetchModels(0, false)
  }, [fetchModels])

  useEffect(() => {
    fetch('/api/models/registry/categories').then((r) => r.json()).then((d) => setCategories(d.categories || [])).catch(() => {})
    fetch('/api/mcp/manifest').then((r) => r.json()).then(setMcpManifest).catch(() => {})
  }, [])

  const openDetail = async (model) => {
    setSelected(model)
    setDetail(null)
    try {
      const res = await fetch(`/api/models/registry/${encodeURIComponent(model.slug)}`)
      if (res.ok) setDetail(await res.json())
    } catch {
      /* keep summary only */
    }
  }

  const loadMore = () => {
    const next = offset + PAGE_SIZE
    setOffset(next)
    fetchModels(next, true)
  }

  const capabilityOptions = useMemo(() => {
    const counts = stats?.capability_counts || {}
    return Object.keys(counts).sort()
  }, [stats])

  const standardOptions = useMemo(() => {
    const counts = stats?.standard_counts || {}
    return Object.keys(counts).sort()
  }, [stats])

  const currentDetail = detail || selected

  return (
    <div className="flex flex-col gap-5 pb-10">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">{t('modelRegistry.title')}</h1>
          <p className="text-sm text-text-dim mt-1 max-w-2xl">{t('modelRegistry.subtitle')}</p>
        </div>
        <button
          onClick={() => setShowMcp((v) => !v)}
          className="flex items-center gap-2 px-3.5 py-2 rounded-xl border border-accent/40 bg-accent/10 text-accent text-xs font-label hover:bg-accent/20 transition-colors"
        >
          <span className="text-base leading-none">⌘</span>
          {showMcp ? t('mcp.hidePanel') : t('mcp.showPanel')}
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <StatCard label={t('modelRegistry.statModels')} value={stats?.total_models ?? '—'} hint={t('modelRegistry.statModelsHint')} />
        <StatCard label={t('modelRegistry.statCategories')} value={categories.length || '—'} hint={t('modelRegistry.statCategoriesHint')} />
        <StatCard label={t('modelRegistry.statStandards')} value={stats?.standards_supported?.length || '—'} hint="MCP · OpenAI · Ollama · GGUF" />
        <StatCard label={t('modelRegistry.statMatches')} value={total} hint={t('modelRegistry.statMatchesHint')} />
      </div>

      {/* MCP panel */}
      {showMcp && mcpManifest && (
        <div className="rounded-2xl border border-accent/30 bg-accent/5 p-5">
          <div className="flex items-center gap-2">
            <span className="text-lg">⌘</span>
            <h2 className="font-semibold">{t('mcp.title')}</h2>
            <Badge className="bg-accent/15 text-accent border-accent/30">Model Context Protocol</Badge>
          </div>
          <p className="text-xs text-text-dim mt-2 max-w-3xl">{t('mcp.description')}</p>

          <div className="grid md:grid-cols-2 gap-4 mt-4">
            <div className="rounded-xl border border-border/60 bg-surface-high/50 p-4">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-label uppercase tracking-wider text-text-dim">{t('mcp.httpTransport')}</h3>
                <CopyButton text={`POST ${mcpManifest?.transports?.http?.endpoint || '/api/mcp'}`} label="COPY" />
              </div>
              <code className="block text-[11px] mt-2 bg-surface rounded-lg p-2.5 overflow-x-auto">
                {`POST http://127.0.0.1:9000${mcpManifest?.transports?.http?.endpoint || '/api/mcp'}`}
              </code>
              <div className="text-[10px] text-text-dim mt-2">{mcpManifest?.transports?.http?.encoding}</div>
            </div>

            <div className="rounded-xl border border-border/60 bg-surface-high/50 p-4">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-label uppercase tracking-wider text-text-dim">{t('mcp.stdioTransport')}</h3>
                <CopyButton text={mcpManifest?.transports?.stdio?.command || 'python -m daemon.mcp_server'} label="COPY" />
              </div>
              <code className="block text-[11px] mt-2 bg-surface rounded-lg p-2.5 overflow-x-auto">
                {mcpManifest?.transports?.stdio?.command || 'python -m daemon.mcp_server'}
              </code>
              <div className="text-[10px] text-text-dim mt-2">{mcpManifest?.transports?.stdio?.encoding}</div>
            </div>
          </div>

          <div className="grid md:grid-cols-2 gap-4 mt-4">
            <div className="rounded-xl border border-border/60 bg-surface-high/50 p-4">
              <h3 className="text-xs font-label uppercase tracking-wider text-text-dim">VS Code mcp.json</h3>
              <div className="flex justify-end mt-1">
                <CopyButton text={JSON.stringify(mcpManifest?.client_config_examples?.vscode_mcp_json || {}, null, 2)} label="COPY" />
              </div>
              <pre className="text-[11px] mt-1 bg-surface rounded-lg p-2.5 overflow-x-auto">
                {JSON.stringify(mcpManifest?.client_config_examples?.vscode_mcp_json || {}, null, 2)}
              </pre>
            </div>
            <div className="rounded-xl border border-border/60 bg-surface-high/50 p-4">
              <h3 className="text-xs font-label uppercase tracking-wider text-text-dim">Claude Desktop</h3>
              <div className="flex justify-end mt-1">
                <CopyButton text={JSON.stringify(mcpManifest?.client_config_examples?.claude_desktop || {}, null, 2)} label="COPY" />
              </div>
              <pre className="text-[11px] mt-1 bg-surface rounded-lg p-2.5 overflow-x-auto">
                {JSON.stringify(mcpManifest?.client_config_examples?.claude_desktop || {}, null, 2)}
              </pre>
            </div>
          </div>

          <div className="mt-4">
            <h3 className="text-xs font-label uppercase tracking-wider text-text-dim">{t('mcp.tools')}</h3>
            <div className="grid md:grid-cols-2 gap-2 mt-2">
              {(mcpManifest?.tools || []).map((tool) => (
                <div key={tool.name} className="rounded-lg border border-border/50 bg-surface-high/40 px-3 py-2">
                  <code className="text-[11px] text-accent">{tool.name}</code>
                  <div className="text-[10px] text-text-dim mt-0.5 leading-relaxed">{tool.description}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-col gap-3">
        <div className="flex flex-wrap gap-3">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t('modelRegistry.searchPlaceholder')}
            className="flex-1 min-w-[240px] px-4 py-2.5 rounded-xl border border-border/60 bg-surface-high/50 text-sm outline-none focus:border-accent/60 transition-colors"
          />
          <select
            value={capability}
            onChange={(e) => setCapability(e.target.value)}
            className="px-3 py-2.5 rounded-xl border border-border/60 bg-surface-high/50 text-xs outline-none focus:border-accent/60"
          >
            <option value="">{t('modelRegistry.allCapabilities')}</option>
            {capabilityOptions.map((cap) => (
              <option key={cap} value={cap}>{cap} ({stats?.capability_counts?.[cap] ?? 0})</option>
            ))}
          </select>
          <select
            value={standard}
            onChange={(e) => setStandard(e.target.value)}
            className="px-3 py-2.5 rounded-xl border border-border/60 bg-surface-high/50 text-xs outline-none focus:border-accent/60"
          >
            <option value="">{t('modelRegistry.allStandards')}</option>
            {standardOptions.map((std) => (
              <option key={std} value={std}>{std} ({stats?.standard_counts?.[std] ?? 0})</option>
            ))}
          </select>
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            className="px-3 py-2.5 rounded-xl border border-border/60 bg-surface-high/50 text-xs outline-none focus:border-accent/60"
          >
            <option value="name">{t('modelRegistry.sortName')}</option>
            <option value="params_desc">{t('modelRegistry.sortParamsDesc')}</option>
            <option value="params_asc">{t('modelRegistry.sortParamsAsc')}</option>
            <option value="context_desc">{t('modelRegistry.sortContext')}</option>
            <option value="vram_asc">{t('modelRegistry.sortVram')}</option>
          </select>
        </div>

        {/* Category chips */}
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setCategory('')}
            className={`px-3 py-1.5 rounded-full border text-[11px] font-label transition-colors ${!category ? 'bg-accent text-white border-accent' : 'border-border/60 text-text-dim hover:border-border'}`}
          >
            {t('modelRegistry.allCategories')}
          </button>
          {categories.map((cat) => (
            <button
              key={cat.slug}
              onClick={() => setCategory(category === cat.slug ? '' : cat.slug)}
              className={`px-3 py-1.5 rounded-full border text-[11px] font-label transition-colors ${category === cat.slug ? 'bg-accent text-white border-accent' : 'border-border/60 text-text-dim hover:border-border'}`}
            >
              {cat.label} · {cat.count}
            </button>
          ))}
        </div>
      </div>

      {/* Model grid */}
      {loading && !models.length ? (
        <div className="text-center text-text-dim text-sm py-16">{t('modelRegistry.loading')}</div>
      ) : models.length === 0 ? (
        <div className="text-center text-text-dim text-sm py-16">{t('modelRegistry.empty')}</div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
          {models.map((model) => (
            <button
              key={model.slug}
              onClick={() => openDetail(model)}
              className="text-left rounded-2xl border border-border/60 bg-surface-high/50 p-4 hover:border-accent/50 hover:bg-surface-high transition-colors flex flex-col gap-2.5"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="font-medium text-sm truncate">{model.name}</div>
                  <div className="text-[10px] text-text-dim truncate">{model.family} · {model.publisher}</div>
                </div>
                <Badge className={CATEGORY_COLORS[model.category] || 'bg-surface text-text-dim border-border/60'}>
                  {model.category}
                </Badge>
              </div>

              <p className="text-[11px] text-text-dim leading-relaxed line-clamp-2">
                {(t.language === 'vi' && model.description_vi) ? model.description_vi : model.description}
              </p>

              <div className="flex flex-wrap gap-1.5 text-[10px] text-text-dim">
                {model.params_b ? <Badge className="border-border/50 text-text-dim">{model.params_b}B</Badge> : null}
                {model.context_window ? <Badge className="border-border/50 text-text-dim">{Math.round(model.context_window / 1024)}K ctx</Badge> : null}
                {model.min_gpu_ram_gb ? <Badge className="border-border/50 text-text-dim">≥{model.min_gpu_ram_gb}GB</Badge> : null}
              </div>

              <div className="flex flex-wrap gap-1.5">
                {(model.capabilities || []).slice(0, 3).map((cap) => (
                  <Badge key={cap} className="bg-accent/10 text-accent border-accent/25">{cap}</Badge>
                ))}
                {(model.standards || []).includes('mcp') && (
                  <Badge className="bg-emerald-500/15 text-emerald-300 border-emerald-400/30">MCP</Badge>
                )}
              </div>
            </button>
          ))}
        </div>
      )}

      {/* Load more */}
      {models.length < total && (
        <div className="flex justify-center">
          <button
            onClick={loadMore}
            disabled={loading}
            className="px-6 py-2.5 rounded-xl border border-border/60 text-xs font-label hover:border-accent/60 hover:text-accent transition-colors disabled:opacity-50"
          >
            {loading ? t('modelRegistry.loading') : t('modelRegistry.loadMore', { count: Math.min(PAGE_SIZE, total - models.length) })}
          </button>
        </div>
      )}

      {/* Detail modal */}
      {currentDetail && (
        <div
          className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4"
          onClick={() => { setSelected(null); setDetail(null) }}
        >
          <div
            className="w-full max-w-2xl max-h-[85vh] overflow-y-auto rounded-2xl border border-border/70 bg-surface p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="text-lg font-semibold">{currentDetail.name}</h2>
                <div className="text-xs text-text-dim mt-0.5">{currentDetail.family} · {currentDetail.publisher}</div>
              </div>
              <button
                onClick={() => { setSelected(null); setDetail(null) }}
                className="text-text-dim hover:text-text text-xl leading-none px-2"
              >
                ×
              </button>
            </div>

            <div className="flex flex-wrap gap-1.5 mt-3">
              <Badge className={CATEGORY_COLORS[currentDetail.category] || 'border-border/60 text-text-dim'}>{currentDetail.category}</Badge>
              <Badge className="border-border/50 text-text-dim">{currentDetail.task}</Badge>
              {(currentDetail.standards || []).map((std) => (
                <Badge key={std} className={std === 'mcp' ? 'bg-emerald-500/15 text-emerald-300 border-emerald-400/30' : 'border-border/50 text-text-dim'}>
                  {std}
                </Badge>
              ))}
            </div>

            <p className="text-xs text-text-dim leading-relaxed mt-3">
              {(t.language === 'vi' && currentDetail.description_vi) ? currentDetail.description_vi : currentDetail.description}
            </p>

            <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mt-4">
              <Field label={t('modelRegistry.fieldParams')} value={currentDetail.params_b ? `${currentDetail.params_b}B` : ''} />
              <Field label={t('modelRegistry.fieldContext')} value={currentDetail.context_window ? `${currentDetail.context_window.toLocaleString()} tokens` : ''} />
              <Field label={t('modelRegistry.fieldVram')} value={currentDetail.min_gpu_ram_gb ? `≥ ${currentDetail.min_gpu_ram_gb} GB` : ''} />
              <Field label={t('modelRegistry.fieldLicense')} value={currentDetail.license} />
              <Field label={t('modelRegistry.fieldLanguages')} value={currentDetail.languages} />
              <Field label={t('modelRegistry.fieldFormats')} value={currentDetail.formats} />
              <Field label={t('modelRegistry.fieldQuants')} value={currentDetail.quants} />
              <Field label={t('modelRegistry.fieldApiCompat')} value={currentDetail.api_compat} />
              <Field label={t('modelRegistry.fieldCapabilities')} value={currentDetail.capabilities} />
            </div>

            <div className="mt-4 space-y-2">
              {currentDetail.hf_repo && (
                <div className="flex items-center gap-2 text-xs">
                  <span className="text-text-dim font-label text-[10px] uppercase tracking-wider w-28 shrink-0">Hugging Face</span>
                  <a href={`https://huggingface.co/${currentDetail.hf_repo}`} target="_blank" rel="noreferrer" className="text-accent hover:underline truncate">{currentDetail.hf_repo}</a>
                </div>
              )}
              {currentDetail.ollama_tag && (
                <div className="flex items-center gap-2 text-xs">
                  <span className="text-text-dim font-label text-[10px] uppercase tracking-wider w-28 shrink-0">Ollama</span>
                  <code className="text-xs">ollama pull {currentDetail.ollama_tag}</code>
                  <CopyButton text={`ollama pull ${currentDetail.ollama_tag}`} label="COPY" />
                </div>
              )}
              {(currentDetail.recommended_recipes || []).length > 0 && (
                <div className="flex items-start gap-2 text-xs">
                  <span className="text-text-dim font-label text-[10px] uppercase tracking-wider w-28 shrink-0 mt-0.5">{t('modelRegistry.fieldRecipes')}</span>
                  <div className="flex flex-wrap gap-1.5">
                    {currentDetail.recommended_recipes.map((recipe) => (
                      <Badge key={recipe} className="border-border/50 text-text-dim">{recipe}</Badge>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
