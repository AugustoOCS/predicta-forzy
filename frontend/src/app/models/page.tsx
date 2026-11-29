"use client";



// Modelos / IA: estado dos modelos de ML (baseline, anomalia, RUL) e retreino

// sob demanda. Consome GET /ml/status e POST /ml/train (engineer+).



import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { useState } from "react";

import { Cpu, RefreshCw, ServerCrash } from "lucide-react";



import { AppShell } from "@/components/AppShell";

import { EmptyState } from "@/components/EmptyState";

import { Button } from "@/components/ui/button";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

import { Skeleton } from "@/components/ui/skeleton";

import { getMlStatus, trainModels } from "@/lib/api";

import { hasRole, useAuth } from "@/lib/auth";

import { useToasts } from "@/lib/toast";

import { usePageTitle } from "@/lib/usePageTitle";



const MODELS = [

  {

    name: "Baseline",

    algo: "Isolation Forest",

    desc: "Desvio do ponto de operação normal sobre os 6 sensores.",

  },

  {

    name: "Anomalia",

    algo: "Autoencoder (MLP)",

    desc: "Erro de reconstrução sobre janelas de vibração.",

  },

  {

    name: "RUL",

    algo: "Regressão linear",

    desc: "Tendência de vibração até o limite ISO 10816.",

  },

];



export default function ModelsPage() {

  usePageTitle("Modelos / IA");

  const queryClient = useQueryClient();

  const push = useToasts((state) => state.push);

  const role = useAuth((state) => state.role);

  const [assetTag, setAssetTag] = useState("MTR-001");

  const [normalStart, setNormalStart] = useState("");

  const [normalEnd, setNormalEnd] = useState("");

  const [confirmedNormal, setConfirmedNormal] = useState(false);

  const validWindow = assetTag.trim().length > 0 && normalStart && normalEnd &&

    new Date(normalStart).getTime() < new Date(normalEnd).getTime();

  const canTrain = hasRole(role, "engineer");



  const statusQuery = useQuery({

    queryKey: ["ml-status"],

    queryFn: getMlStatus,

    refetchInterval: 15000,

  });



  const trainMutation = useMutation({

    mutationFn: trainModels,

    onSuccess: () => {

      void queryClient.invalidateQueries({ queryKey: ["ml-status"] });

      push({ title: "Modelos retreinados", severity: "info" });

    },

    onError: (error) =>

      push({

        title: "Falha ao retreinar",

        description: error instanceof Error ? error.message : undefined,

        severity: "critical",

      }),

  });



  const status = statusQuery.data;



  return (

    <AppShell>

      <div className="mb-4 flex flex-wrap items-center gap-3">

        <Cpu className="h-5 w-5 text-cyan-400" />

        <h1 className="text-xl font-semibold text-slate-100">Modelos / IA</h1>

        <Button

          className="ml-auto"

          onClick={() => trainMutation.mutate({

            asset_tag: assetTag.trim(), normal_start: new Date(normalStart).toISOString(),

            normal_end: new Date(normalEnd).toISOString(), confirmed_normal: true,

          })}

          disabled={!canTrain || !validWindow || !confirmedNormal || trainMutation.isPending}

          title={canTrain ? undefined : "Requer papel engenheiro"}

        >

          <RefreshCw

            className={`h-4 w-4 ${trainMutation.isPending ? "animate-spin" : ""}`}

          />

          {trainMutation.isPending ? "Retreinando..." : "Retreinar modelos"}

        </Button>

      </div>

      <p className="mb-5 text-sm text-slate-400">

        Selecione um período de operação normal verificado para treinar. As

        predições por ativo aparecem na seção &quot;Saúde do ativo&quot; de cada motor.

      </p>



      <fieldset disabled={!canTrain || trainMutation.isPending} className="mb-6 grid gap-3 text-sm text-slate-300 md:grid-cols-3">

        <legend className="mb-2">Janela de referência normal (horário local)</legend>

        <label>Ativo

          <input className="mt-1 block w-full rounded bg-slate-800 p-2" value={assetTag} onChange={(e) => { setAssetTag(e.target.value); setConfirmedNormal(false); }} />

        </label>

        <label>Início

          <input type="datetime-local" className="mt-1 block w-full rounded bg-slate-800 p-2" value={normalStart} onChange={(e) => { setNormalStart(e.target.value); setConfirmedNormal(false); }} />

        </label>

        <label>Fim

          <input type="datetime-local" className="mt-1 block w-full rounded bg-slate-800 p-2" value={normalEnd} onChange={(e) => { setNormalEnd(e.target.value); setConfirmedNormal(false); }} />

        </label>

        <label className="md:col-span-3">

          <input type="checkbox" checked={confirmedNormal} onChange={(e) => setConfirmedNormal(e.target.checked)} className="mr-2" />

          Verifiquei que este ativo operou normalmente no período selecionado.

        </label>

        <p className="text-xs text-slate-400 md:col-span-3">Sem modelo validado, as predições permanecem indisponíveis. A confirmação humana não substitui a validação com falhas reais.</p>

      </fieldset>



      {statusQuery.isError && (

        <EmptyState

          icon={ServerCrash}

          title="Não foi possível carregar o estado dos modelos"

          action={

            <Button variant="outline" onClick={() => void statusQuery.refetch()}>

              Tentar novamente

            </Button>

          }

        />

      )}



      {/* Estado do bundle atual */}

      <div className="mb-6 grid grid-cols-2 gap-4 md:grid-cols-4">

        <Card className="p-4">

          <p className="text-xs text-slate-500">Estado</p>

          {statusQuery.isLoading ? (

            <Skeleton className="mt-1 h-7 w-24" />

          ) : (

            <p

              className={`mt-1 text-lg font-semibold ${

                status?.ready ? "text-emerald-400" : "text-amber-400"

              }`}

            >

              {status?.ready ? "Treinado" : "Aguardando dados"}

            </p>

          )}

        </Card>

        <Card className="p-4">

          <p className="text-xs text-slate-500">Versão</p>

          {statusQuery.isLoading ? (

            <Skeleton className="mt-1 h-7 w-24" />

          ) : (

            <p className="mt-1 truncate text-lg font-semibold text-slate-100">

              {status?.model_version ?? "--"}

            </p>

          )}

        </Card>

        <Card className="p-4">

          <p className="text-xs text-slate-500">Amostras de treino</p>

          {statusQuery.isLoading ? (

            <Skeleton className="mt-1 h-7 w-16" />

          ) : (

            <p className="mt-1 text-lg font-semibold tabular-nums text-slate-100">

              {status?.n_samples?.toLocaleString("pt-BR") ?? "--"}

            </p>

          )}

        </Card>

        <Card className="p-4">

          <p className="text-xs text-slate-500">Treinado em</p>

          {statusQuery.isLoading ? (

            <Skeleton className="mt-1 h-7 w-28" />

          ) : (

            <p className="mt-1 text-sm font-medium text-slate-100">

              {status?.trained_at

                ? new Date(status.trained_at).toLocaleString("pt-BR")

                : "--"}

            </p>

          )}

        </Card>

      </div>



      {/* Catálogo de modelos */}

      <div className="grid gap-4 md:grid-cols-3">

        {MODELS.map((model) => (

          <Card key={model.name}>

            <CardHeader>

              <CardTitle>{model.name}</CardTitle>

              <p className="text-xs text-cyan-400">{model.algo}</p>

            </CardHeader>

            <CardContent>

              <p className="text-sm text-slate-400">{model.desc}</p>

            </CardContent>

          </Card>

        ))}

      </div>

    </AppShell>

  );

}
