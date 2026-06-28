from fastapi import FastAPI, Depends, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from database import engine, Base, get_db
import models
from models import Veiculo, Manutencao, Abastecimento, RegraManutencao, veiculo_regras
import datetime

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

templates = Jinja2Templates(directory="templates")

notificacoes_simuladas = []
MAX_NOTIFICACOES = 50


def calcular_status_veiculo(veiculo_id: int, db: Session):
    veiculo = db.query(Veiculo).filter(Veiculo.id == veiculo_id).first()
    if not veiculo:
        return None

    status_info = {
        "status": "ok",
        "km_restante": None,
        "proxima_revisao": None,
        "alertas": []
    }

    abastecimentos = db.query(Abastecimento).filter(
        Abastecimento.veiculo_id == veiculo_id
    ).order_by(Abastecimento.data.desc()).limit(10).all()

    ultimo_abastecimento = abastecimentos[0] if abastecimentos else None
    ultima_manutencao_qualquer = db.query(Manutencao).filter(
        Manutencao.veiculo_id == veiculo_id
    ).order_by(Manutencao.data.desc()).first()

    km_info = {"km": veiculo.km_atual, "data": None, "origem": "cadastro"}
    if ultimo_abastecimento and (not ultima_manutencao_qualquer or ultimo_abastecimento.km_informado >= ultima_manutencao_qualquer.km_execucao):
        km_info["km"] = ultimo_abastecimento.km_informado
        km_info["data"] = ultimo_abastecimento.data.strftime("%d/%m/%Y")
        km_info["origem"] = "abastecimento"
    elif ultima_manutencao_qualquer:
        km_info["km"] = ultima_manutencao_qualquer.km_execucao
        km_info["data"] = ultima_manutencao_qualquer.data.strftime("%d/%m/%Y")
        km_info["origem"] = "manutencao"

    if km_info["km"] > veiculo.km_atual:
        veiculo.km_atual = km_info["km"]
    status_info["km_info"] = km_info

    if abastecimentos and len(abastecimentos) >= 2:
        medias = []
        for i in range(len(abastecimentos) - 1):
            a2 = abastecimentos[i]
            a1 = abastecimentos[i + 1]
            km_diff = a2.km_informado - a1.km_informado
            days_diff = (a2.data - a1.data).days
            if km_diff > 0 and days_diff > 0:
                medias.append(km_diff / days_diff)
        if medias:
            status_info["media_diaria_km"] = sum(medias) / len(medias)
        else:
            status_info["media_diaria_km"] = 0
    else:
        status_info["media_diaria_km"] = 0
    status_info["media_km_mes"] = status_info["media_diaria_km"] * 30

    regras = veiculo.regras

    SEVERITY = {"ok": 0, "atencao": 1, "critico": 2}

    for regra in regras:
        ultima_manutencao = db.query(Manutencao).filter(
            Manutencao.veiculo_id == veiculo_id,
            Manutencao.descricao == regra.nome_servico
        ).order_by(Manutencao.data.desc()).first()

        km_restante = None
        if regra.intervalo_km and regra.intervalo_km > 0:
            if ultima_manutencao:
                km_restante = (ultima_manutencao.km_execucao + regra.intervalo_km) - veiculo.km_atual
            else:
                km_restante = regra.intervalo_km - veiculo.km_atual

        dias_restantes = None
        if regra.intervalo_meses and regra.intervalo_meses > 0 and ultima_manutencao:
            data_limite = ultima_manutencao.data + datetime.timedelta(days=regra.intervalo_meses * 30)
            dias_restantes = (data_limite - datetime.datetime.now()).days

        status_km = "ok"
        if km_restante is not None:
            if km_restante <= 0:
                status_km = "critico"
            elif km_restante <= (regra.intervalo_km * 0.1):
                status_km = "atencao"

        status_tempo = "critico" if (regra.intervalo_meses and regra.intervalo_meses > 0 and not ultima_manutencao) else "ok"
        if dias_restantes is not None:
            if dias_restantes <= 0:
                status_tempo = "critico"
            elif dias_restantes <= (regra.intervalo_meses * 30 * 0.1):
                status_tempo = "atencao"

        status = {0: "ok", 1: "atencao", 2: "critico"}[
            max(SEVERITY[status_km], SEVERITY[status_tempo])
        ]

        alerta = {
            "servico": regra.nome_servico,
            "km_restante": km_restante,
            "dias_restantes": dias_restantes,
            "intervalo_km": regra.intervalo_km,
            "intervalo_meses": regra.intervalo_meses,
            "status": status
        }

        status_info["alertas"].append(alerta)

    if status_info["alertas"]:
        piores = sorted(status_info["alertas"], key=lambda a: (-SEVERITY[a["status"]],
            a["km_restante"] if a["km_restante"] is not None else float("inf")))
        pior = piores[0]
        status_info["status"] = pior["status"]
        status_info["km_restante"] = pior["km_restante"]

    if status_info["status"] in ("critico", "atencao"):
        for alerta in status_info["alertas"]:
            if alerta["status"] in ("critico", "atencao"):
                motivo = ""
                if alerta["km_restante"] is not None and alerta["km_restante"] <= (alerta["intervalo_km"] * 0.1 if alerta["intervalo_km"] else 0):
                    motivo = f" - KM restante: {int(alerta['km_restante'])}km"
                elif alerta["dias_restantes"] is not None and alerta["dias_restantes"] <= (alerta["intervalo_meses"] * 30 * 0.1 if alerta["intervalo_meses"] else 0):
                    motivo = f" - Dias restantes: {int(alerta['dias_restantes'])}"
                notificacoes_simuladas.insert(0, f"📧 Notificação enviada: Veículo {veiculo.placa} ({alerta['servico']}) em estado {alerta['status'].upper()}{motivo}")
                notificacoes_simuladas.insert(0, f"📱 WhatsApp enviado: Veículo {veiculo.placa} necessita manutenção preventiva urgente")
        notificacoes_simuladas[:] = notificacoes_simuladas[:MAX_NOTIFICACOES]

    if ultima_manutencao_qualquer:
        status_info["ultima_revisao_data"] = ultima_manutencao_qualquer.data.strftime("%d/%m/%Y")
        if ultima_manutencao_qualquer.proxima_revisao_planejada:
            status_info["proxima_revisao"] = ultima_manutencao_qualquer.proxima_revisao_planejada

    if status_info["proxima_revisao"] is None and status_info["alertas"]:
        if status_info["alertas"][0]["km_restante"] is not None:
            status_info["proxima_revisao"] = veiculo.km_atual + status_info["alertas"][0]["km_restante"]
        else:
            status_info["proxima_revisao"] = "N/A (baseado em tempo)"

    status_info["proxima_revisao_mes_ano"] = None
    media_d = status_info.get("media_diaria_km", 0)
    for alerta in status_info.get("alertas", []):
        dias = alerta["dias_restantes"]
        if dias is None and alerta["km_restante"] is not None and media_d > 0:
            dias = int(alerta["km_restante"] / media_d)
        alerta["dias_estimado"] = dias
        if status_info["proxima_revisao_mes_ano"] is None and dias is not None:
            data_limite = datetime.datetime.now() + datetime.timedelta(days=dias)
            status_info["proxima_revisao_mes_ano"] = data_limite.strftime("%m/%Y")

    return status_info


@app.get("/")
def dashboard(request: Request, setor: str = None, db: Session = Depends(get_db)):
    query = db.query(Veiculo)
    if setor:
        query = query.filter(Veiculo.setor == setor)
    veiculos = query.all()
    veiculos_status = []
    total_critico = 0
    total_atencao = 0

    for v in veiculos:
        st = calcular_status_veiculo(v.id, db)
        if st:
            veiculos_status.append((v, st))
            if st["status"] == "critico":
                total_critico += 1
            elif st["status"] == "atencao":
                total_atencao += 1
        else:
            veiculos_status.append((v, {"status": "ok", "km_restante": None, "proxima_revisao": None, "alertas": []}))

    setores = [r[0] for r in db.query(Veiculo.setor).distinct().all()]

    return templates.TemplateResponse(request, "index.html", {
        "veiculos_status": veiculos_status,
        "total_veiculos": len(veiculos),
        "total_critico": total_critico,
        "total_atencao": total_atencao,
        "setor_atual": setor or "",
        "setores": setores,
        "notificacoes_simuladas": notificacoes_simuladas,
        "frota_ativa": len(veiculos) - total_critico
    })


@app.get("/veiculo/novo")
def veiculo_novo_form(request: Request, db: Session = Depends(get_db)):
    regras = db.query(RegraManutencao).all()
    return templates.TemplateResponse(request, "veiculo_form.html", {"veiculo": None, "regras": regras})


@app.post("/veiculo/novo")
def veiculo_novo_save(
    request: Request,
    placa: str = Form(...),
    modelo: str = Form(...),
    tipo: str = Form(...),
    setor: str = Form(...),
    km_atual: float = Form(...),
    regras: list[str] = Form(default=[]),
    db: Session = Depends(get_db)
):
    veiculo = Veiculo(placa=placa, modelo=modelo, tipo=tipo, setor=setor, km_atual=km_atual)
    if regras:
        ids = [int(r) for r in regras]
        veiculo.regras = db.query(RegraManutencao).filter(RegraManutencao.id.in_(ids)).all()
    db.add(veiculo)
    db.commit()
    return RedirectResponse(url="/", status_code=303)


@app.get("/veiculo/{veiculo_id}")
def veiculo_detalhes(veiculo_id: int, request: Request, aba: str = "abastecimentos", filtro_status: str = None, db: Session = Depends(get_db)):
    veiculo = db.query(Veiculo).filter(Veiculo.id == veiculo_id).first()
    if not veiculo:
        return RedirectResponse(url="/", status_code=303)

    abastecimentos = db.query(Abastecimento).filter(
        Abastecimento.veiculo_id == veiculo_id
    ).order_by(Abastecimento.data.desc()).all()

    manutencoes = db.query(Manutencao).filter(
        Manutencao.veiculo_id == veiculo_id
    ).order_by(Manutencao.data.desc()).all()

    proximas_revisoes = []
    for regra in veiculo.regras:
        ultima = db.query(Manutencao).filter(
            Manutencao.veiculo_id == veiculo_id,
            Manutencao.descricao == regra.nome_servico
        ).order_by(Manutencao.data.desc()).first()

        if ultima:
            km_proxima = ultima.km_execucao + regra.intervalo_km
        else:
            km_proxima = regra.intervalo_km

        data_proxima = None
        if regra.intervalo_meses:
            ref = ultima.data if ultima else datetime.datetime.now()
            total_meses = ref.month - 1 + regra.intervalo_meses
            ano = ref.year + total_meses // 12
            mes = total_meses % 12 + 1
            data_proxima = datetime.datetime(ano, mes, ref.day) if ref.day <= 28 else datetime.datetime(ano, mes, 1)

        proximas_revisoes.append({
            "servico": regra.nome_servico,
            "km_proxima": km_proxima,
            "data_proxima": data_proxima.strftime("%m/%Y") if data_proxima else "-"
        })

    st = calcular_status_veiculo(veiculo_id, db)

    revisoes_com_estimativa = []
    for r in proximas_revisoes:
        r["media_km_mes"] = round(st["media_km_mes"]) if st and st.get("media_km_mes") else 0
        if r["media_km_mes"] > 0 and st:
            for alerta in st.get("alertas", []):
                if alerta["servico"] == r["servico"] and alerta.get("dias_estimado") is not None:
                    r["dias_estimado"] = alerta["dias_estimado"]
                    r["data_estimada"] = (datetime.datetime.now() + datetime.timedelta(days=alerta["dias_estimado"])).strftime("%m/%Y")
                    break
        revisoes_com_estimativa.append(r)

    manutencao_status_map = {}
    if st:
        for alerta in st.get("alertas", []):
            if alerta.get("dias_estimado") is not None:
                manutencao_status_map[alerta["servico"]] = alerta

    for r in revisoes_com_estimativa:
        a = manutencao_status_map.get(r["servico"])
        r["status"] = a["status"] if a else None

    if filtro_status and aba == "revisoes":
        revisoes_com_estimativa = [r for r in revisoes_com_estimativa if r.get("status") == filtro_status]

    return templates.TemplateResponse(request, "veiculo_detalhes.html", {
        "veiculo": veiculo,
        "aba": aba,
        "status": st["status"] if st else "ok",
        "km_info": st["km_info"] if st else {"km": veiculo.km_atual, "data": None, "origem": "cadastro"},
        "abastecimentos": abastecimentos,
        "manutencoes": manutencoes,
        "proximas_revisoes": revisoes_com_estimativa,
        "media_km_mes": round(st["media_km_mes"]) if st and st.get("media_km_mes") else 0,
        "manutencao_status_map": manutencao_status_map,
        "filtro_status": filtro_status or ""
    })


@app.get("/veiculos")
def list_veiculos(
    request: Request,
    setor: str = None,
    status: str = None,
    tipo: str = None,
    q: str = None,
    ordenar_por: str = "status",
    ordem: str = "asc",
    db: Session = Depends(get_db)
):
    veiculos = db.query(Veiculo).all()
    veiculos_com_km = []
    for v in veiculos:
        st = calcular_status_veiculo(v.id, db)
        km_info = st["km_info"] if st else {"km": v.km_atual, "data": None, "origem": "cadastro"}
        veiculos_com_km.append((v, km_info, st))

    if setor:
        veiculos_com_km = [(v, km, st) for v, km, st in veiculos_com_km if v.setor == setor]
    if tipo:
        veiculos_com_km = [(v, km, st) for v, km, st in veiculos_com_km if v.tipo == tipo]
    if status:
        veiculos_com_km = [(v, km, st) for v, km, st in veiculos_com_km if st["status"] == status]
    if q:
        ql = q.lower()
        veiculos_com_km = [(v, km, st) for v, km, st in veiculos_com_km if ql in v.placa.lower() or ql in v.modelo.lower()]

    SEVERITY_SORT = {"critico": 0, "atencao": 1, "ok": 2}
    reverse = ordem == "desc"
    if ordenar_por == "status":
        veiculos_com_km.sort(key=lambda x: SEVERITY_SORT[x[2]["status"]], reverse=reverse)
    elif ordenar_por == "placa":
        veiculos_com_km.sort(key=lambda x: x[0].placa.lower(), reverse=reverse)
    elif ordenar_por == "km":
        veiculos_com_km.sort(key=lambda x: x[1]["km"], reverse=reverse)
    elif ordenar_por == "prox_revisao":
        def prox_key(item):
            v = item[2].get("proxima_revisao")
            if isinstance(v, (int, float)):
                return v
            return float("inf") if v else float("inf")
        veiculos_com_km.sort(key=prox_key, reverse=reverse)
    elif ordenar_por == "media_km_mes":
        veiculos_com_km.sort(key=lambda x: x[2].get("media_km_mes", 0) or 0, reverse=reverse)
    elif ordenar_por == "modelo":
        veiculos_com_km.sort(key=lambda x: x[0].modelo.lower(), reverse=reverse)
    elif ordenar_por == "setor":
        veiculos_com_km.sort(key=lambda x: x[0].setor.lower(), reverse=reverse)
    elif ordenar_por == "tipo":
        veiculos_com_km.sort(key=lambda x: x[0].tipo.lower(), reverse=reverse)

    setores = sorted(set(r[0] for r in db.query(Veiculo.setor).distinct().all()))
    tipos = sorted(set(r[0] for r in db.query(Veiculo.tipo).distinct().all()))

    return templates.TemplateResponse(request, "veiculos_list.html", {
        "veiculos_com_km": veiculos_com_km,
        "setores": setores,
        "tipos": tipos,
        "filtro_setor": setor or "",
        "filtro_status": status or "",
        "filtro_tipo": tipo or "",
        "filtro_q": q or "",
        "ordenar_por": ordenar_por,
        "ordem": ordem
    })


@app.get("/veiculo/{veiculo_id}/editar")
def veiculo_editar_form(veiculo_id: int, request: Request, db: Session = Depends(get_db)):
    veiculo = db.query(Veiculo).filter(Veiculo.id == veiculo_id).first()
    regras = db.query(RegraManutencao).all()
    regras_ids = {r.id for r in veiculo.regras} if veiculo else set()
    st = calcular_status_veiculo(veiculo_id, db)
    km_atual = st["km_info"]["km"] if st else veiculo.km_atual
    return templates.TemplateResponse(request, "veiculo_form.html", {
        "veiculo": veiculo, "regras": regras, "regras_ids": regras_ids, "km_atual_calculado": km_atual
    })


@app.post("/veiculo/{veiculo_id}/editar")
def veiculo_editar_save(
    veiculo_id: int,
    request: Request,
    placa: str = Form(...),
    modelo: str = Form(...),
    tipo: str = Form(...),
    setor: str = Form(...),
    km_atual: float = Form(...),
    regras: list[str] = Form(default=[]),
    db: Session = Depends(get_db)
):
    veiculo = db.query(Veiculo).filter(Veiculo.id == veiculo_id).first()
    if veiculo:
        veiculo.placa = placa
        veiculo.modelo = modelo
        veiculo.tipo = tipo
        veiculo.setor = setor
        veiculo.km_atual = km_atual
        ids = [int(r) for r in regras]
        veiculo.regras = db.query(RegraManutencao).filter(RegraManutencao.id.in_(ids)).all() if ids else []
        db.commit()
    return RedirectResponse(url="/", status_code=303)


@app.get("/veiculo/{veiculo_id}/manutencoes")
def manutencoes_list(veiculo_id: int, request: Request, db: Session = Depends(get_db)):
    veiculo = db.query(Veiculo).filter(Veiculo.id == veiculo_id).first()
    manutencoes = db.query(Manutencao).filter(
        Manutencao.veiculo_id == veiculo_id
    ).order_by(Manutencao.data.desc()).all()
    return templates.TemplateResponse(request, "manutencoes_list.html", {
        "veiculo": veiculo,
        "manutencoes": manutencoes
    })


@app.get("/veiculo/{veiculo_id}/manutencao/nova")
def manutencao_nova_form(veiculo_id: int, request: Request, db: Session = Depends(get_db)):
    veiculo = db.query(Veiculo).filter(Veiculo.id == veiculo_id).first()
    regras = veiculo.regras if veiculo else []
    st = calcular_status_veiculo(veiculo_id, db)
    km_info = st["km_info"] if st else {"km": veiculo.km_atual, "data": None, "origem": "cadastro"}
    return templates.TemplateResponse(request, "manutencao_form.html", {
        "veiculo": veiculo,
        "manutencao": None,
        "regras": regras,
        "regra_selecionada": None,
        "km_info": km_info,
        "now": datetime.datetime.now().strftime("%Y-%m-%d")
    })


@app.post("/veiculo/{veiculo_id}/manutencao/nova")
def manutencao_nova_save(
    veiculo_id: int,
    request: Request,
    data: str = Form(...),
    km_execucao: float = Form(...),
    descricao: str = Form(...),
    proxima_revisao_planejada: float = Form(None),
    regra_id: int = Form(None),
    db: Session = Depends(get_db)
):
    data_parsed = datetime.datetime.strptime(data, "%Y-%m-%d")

    if regra_id:
        regra = db.query(RegraManutencao).filter(RegraManutencao.id == regra_id).first()
        if regra:
            descricao = regra.nome_servico
            ultima = db.query(Manutencao).filter(
                Manutencao.veiculo_id == veiculo_id,
                Manutencao.descricao == regra.nome_servico
            ).order_by(Manutencao.data.desc()).first()
            if ultima:
                proxima_revisao_planejada = ultima.km_execucao + regra.intervalo_km
            else:
                proxima_revisao_planejada = km_execucao + regra.intervalo_km

    manutencao = Manutencao(
        veiculo_id=veiculo_id,
        data=data_parsed,
        km_execucao=km_execucao,
        descricao=descricao,
        proxima_revisao_planejada=proxima_revisao_planejada
    )
    db.add(manutencao)
    db.commit()
    return RedirectResponse(url=f"/veiculo/{veiculo_id}?aba=manutencoes", status_code=303)


@app.get("/veiculo/{veiculo_id}/manutencao/{manutencao_id}/editar")
def manutencao_editar_form(veiculo_id: int, manutencao_id: int, request: Request, db: Session = Depends(get_db)):
    veiculo = db.query(Veiculo).filter(Veiculo.id == veiculo_id).first()
    manutencao = db.query(Manutencao).filter(Manutencao.id == manutencao_id).first()
    regras = veiculo.regras if veiculo else []
    regra_selecionada = None
    for r in regras:
        if r.nome_servico == manutencao.descricao:
            regra_selecionada = r.id
            break
    st = calcular_status_veiculo(veiculo_id, db)
    km_info = st["km_info"] if st else {"km": veiculo.km_atual, "data": None, "origem": "cadastro"}
    return templates.TemplateResponse(request, "manutencao_form.html", {
        "veiculo": veiculo,
        "manutencao": manutencao,
        "regras": regras,
        "regra_selecionada": regra_selecionada,
        "km_info": km_info,
        "now": datetime.datetime.now().strftime("%Y-%m-%d")
    })

@app.post("/veiculo/{veiculo_id}/manutencao/{manutencao_id}/editar")
def manutencao_editar_save(
    veiculo_id: int,
    manutencao_id: int,
    request: Request,
    data: str = Form(...),
    km_execucao: float = Form(...),
    descricao: str = Form(...),
    proxima_revisao_planejada: float = Form(None),
    regra_id: int = Form(None),
    db: Session = Depends(get_db)
):
    manutencao = db.query(Manutencao).filter(Manutencao.id == manutencao_id).first()
    if manutencao:
        manutencao.data = datetime.datetime.strptime(data, "%Y-%m-%d")
        manutencao.km_execucao = km_execucao
        manutencao.descricao = descricao
        manutencao.proxima_revisao_planejada = proxima_revisao_planejada
        db.commit()
    return RedirectResponse(url=f"/veiculo/{veiculo_id}?aba=manutencoes", status_code=303)


@app.get("/veiculo/{veiculo_id}/abastecer")
def abastecer_form(veiculo_id: int, request: Request, db: Session = Depends(get_db)):
    veiculo = db.query(Veiculo).filter(Veiculo.id == veiculo_id).first()
    st = calcular_status_veiculo(veiculo_id, db)
    km_info = st["km_info"] if st else {"km": veiculo.km_atual, "data": None, "origem": "cadastro"}
    return templates.TemplateResponse(request, "abastecimento_form.html", {
        "veiculo": veiculo,
        "abastecimento": None,
        "km_info": km_info,
        "now": datetime.datetime.now().strftime("%Y-%m-%d")
    })


@app.post("/veiculo/{veiculo_id}/abastecer")
def abastecer_save(
    veiculo_id: int,
    request: Request,
    data: str = Form(...),
    km_informado: float = Form(...),
    litros: float = Form(...),
    db: Session = Depends(get_db)
):
    data_parsed = datetime.datetime.strptime(data, "%Y-%m-%d")
    abastecimento = Abastecimento(
        veiculo_id=veiculo_id,
        data=data_parsed,
        km_informado=km_informado,
        litros=litros
    )
    db.add(abastecimento)
    db.commit()
    return RedirectResponse(url=f"/veiculo/{veiculo_id}?aba=abastecimentos", status_code=303)


@app.get("/veiculo/{veiculo_id}/abastecimento/{abastecimento_id}/editar")
def abastecimento_editar_form(veiculo_id: int, abastecimento_id: int, request: Request, db: Session = Depends(get_db)):
    veiculo = db.query(Veiculo).filter(Veiculo.id == veiculo_id).first()
    abastecimento = db.query(Abastecimento).filter(Abastecimento.id == abastecimento_id).first()
    st = calcular_status_veiculo(veiculo_id, db)
    km_info = st["km_info"] if st else {"km": veiculo.km_atual, "data": None, "origem": "cadastro"}
    return templates.TemplateResponse(request, "abastecimento_form.html", {
        "veiculo": veiculo,
        "abastecimento": abastecimento,
        "km_info": km_info,
        "now": datetime.datetime.now().strftime("%Y-%m-%d")
    })


@app.post("/veiculo/{veiculo_id}/abastecimento/{abastecimento_id}/editar")
def abastecimento_editar_save(
    veiculo_id: int,
    abastecimento_id: int,
    request: Request,
    data: str = Form(...),
    km_informado: float = Form(...),
    litros: float = Form(...),
    db: Session = Depends(get_db)
):
    abastecimento = db.query(Abastecimento).filter(Abastecimento.id == abastecimento_id).first()
    if abastecimento:
        abastecimento.data = datetime.datetime.strptime(data, "%Y-%m-%d")
        abastecimento.km_informado = km_informado
        abastecimento.litros = litros
        db.commit()
    return RedirectResponse(url=f"/veiculo/{veiculo_id}?aba=abastecimentos", status_code=303)


@app.get("/admin/regras")
def regras_list(request: Request, db: Session = Depends(get_db)):
    regras = db.query(RegraManutencao).all()
    return templates.TemplateResponse(request, "regras_list.html", {"regras": regras})


@app.get("/admin/regra/nova")
def regra_nova_form(request: Request):
    return templates.TemplateResponse(request, "regra_form.html", {"regra": None})


@app.post("/admin/regra/nova")
def regra_nova_save(
    request: Request,
    nome_servico: str = Form(...),
    intervalo_km: float = Form(...),
    intervalo_meses: int = Form(...),
    tipo_veiculo: str = Form(...),
    db: Session = Depends(get_db)
):
    regra = RegraManutencao(
        nome_servico=nome_servico,
        intervalo_km=intervalo_km,
        intervalo_meses=intervalo_meses,
        tipo_veiculo=tipo_veiculo
    )
    db.add(regra)
    db.commit()
    return RedirectResponse(url="/admin/regras", status_code=303)


@app.get("/admin/regra/{regra_id}/editar")
def regra_editar_form(regra_id: int, request: Request, db: Session = Depends(get_db)):
    regra = db.query(RegraManutencao).filter(RegraManutencao.id == regra_id).first()
    return templates.TemplateResponse(request, "regra_form.html", {"regra": regra})


@app.post("/admin/regra/{regra_id}/editar")
def regra_editar_save(
    regra_id: int,
    request: Request,
    nome_servico: str = Form(...),
    intervalo_km: float = Form(...),
    intervalo_meses: int = Form(...),
    tipo_veiculo: str = Form(...),
    db: Session = Depends(get_db)
):
    regra = db.query(RegraManutencao).filter(RegraManutencao.id == regra_id).first()
    if regra:
        regra.nome_servico = nome_servico
        regra.intervalo_km = intervalo_km
        regra.intervalo_meses = intervalo_meses
        regra.tipo_veiculo = tipo_veiculo
        db.commit()
    return RedirectResponse(url="/admin/regras", status_code=303)
