/**
 * warhr (Modo FPS) — táticas de combate (estende FpsMission, carregado depois dele).
 *
 * - Cobertura: estruturas, ruínas, destroços, rochas e árvores entre o atirador
 *   e um alvo encostado nelas cortam o dano à distância (vale para o jogador,
 *   aliados e inimigos; corpo a corpo e tiros à queima-roupa ignoram).
 * - Unidades leves (classe com "light" em game.json): pulo (Espaço) e arrancada
 *   contra o inimigo mirado (T). Os inimigos leves de corpo a corpo também
 *   disparam em corrida quando chegam perto.
 * - Apoio aéreo (4, 5, 6): pontos de apoio vêm do desempenho (abates, séries
 *   sem morrer, estruturas); cada poder exige um tempo mínimo de missão e recarrega.
 *
 * Dados: game.json → Cover, LightMoves, Support, SupportScore e Races.*.support.
 */
{
	const proto = FpsMission.prototype;

	// ------------------------------------------------------------ estado --

	const baseStart = proto.Start;
	proto.Start = function()
	{
		this.supportPoints = 0;
		this.supportReady = {};
		this.streak = 0;
		this.marked = new Set();
		this.markedUntil = 0;
		this.strikes = [];
		this.flights = [];
		this.jumpStart = 0;
		this.jumpEnd = 0;
		this.jumpH = 0;
		this.nextJump = 0;
		this.nextDash = 0;
		this.dashing = null;
		this.coverNear = false;
		this.coverHitAt = -1e9;
		this.rushing = new Set();
		baseStart.call(this);
		const opts = (InitAttributes.settings && InitAttributes.settings.W40k) || {};
		// Teste (",support" no menu): pontos e poderes liberados desde o início.
		this.supportTest = !!opts.supportTest;
		if (this.supportTest)
			this.supportPoints = this.data.SupportScore.max;
	};

	proto.MoveBoost = function()
	{
		const now = this.Now();
		return now < this.jumpEnd ? this.data.LightMoves.jump.speed : 1;
	};

	proto.UpdateTactics = function(now)
	{
		this.UpdateJump(now);
		this.UpdateDash(now);
		this.UpdateFlights(now);
		if (!this.nextCoverCheck || now >= this.nextCoverCheck)
		{
			this.nextCoverCheck = now + 300;
			const pos = this.AvatarAlive() && this.AvatarPos();
			this.coverNear = !!pos && this.CoverObstacles(pos.x, pos.z).length > 0;
			this.UpdateRush();
		}
		if (this.marked.size && now > this.markedUntil)
			this.marked.clear();
	};

	// --------------------------------------------------------- cobertura --

	/** Peças com passagem no meio (escadarias, portões, pontes): as partes que bloqueiam; null nas outras. */
	const partsOf = {};
	const obstructionParts = function(ent)
	{
		const cmpTemplateManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager);
		const name = cmpTemplateManager.GetCurrentTemplateName(ent);
		if (partsOf[name] === undefined)
		{
			const parts = cmpTemplateManager.GetTemplate(name)?.Obstruction?.Obstructions;
			partsOf[name] = parts ? Object.keys(parts).map(k => ({
				"x": +parts[k]["@x"], "z": +parts[k]["@z"], "hw": parts[k]["@width"] / 2, "hh": parts[k]["@depth"] / 2
			})) : null;
		}
		return partsOf[name];
	};

	/** Obstáculos fixos (sem movimento) cuja borda está a até reach (padrão: Cover.reach) de (x, z). */
	proto.CoverObstacles = function(x, z, reach)
	{
		const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
		const n = Engine.QueryInterface(SYSTEM_ENTITY, IID_PlayerManager).GetNumPlayers();
		const players = [];
		for (let i = 0; i < n; ++i)
			players.push(i);
		const out = [];
		for (const ent of cmpRangeManager.ExecuteQueryAroundPos(new Vector2D(x, z), 0, reach || this.data.Cover.reach, players, IID_Obstruction, true))
		{
			if (Engine.QueryInterface(ent, IID_UnitMotion) || Engine.QueryInterface(ent, IID_Foundation))
				continue;
			const half = Engine.QueryInterface(ent, IID_Obstruction).GetObstructionHalfSizes();
			const cmpPos = Engine.QueryInterface(ent, IID_Position);
			if (!half || !cmpPos || !cmpPos.IsInWorld() || Math.max(half.x, half.y) < 1.2)
				continue;
			const p = cmpPos.GetPosition2D();
			const rot = cmpPos.GetRotation().y;
			const s = Math.sin(rot), c = Math.cos(rot);
			for (const o of obstructionParts(ent) || [{ "x": 0, "z": 0, "hw": half.x, "hh": half.y }])
				out.push({ "ent": ent, "x": p.x + o.x * c + o.z * s, "z": p.y - o.x * s + o.z * c, "hw": o.hw, "hh": o.hh, "rot": rot });
		}
		return out;
	};

	/**
	 * Trecho [entrada, saída] (0 a 1) do segmento alvo→atirador dentro do
	 * retângulo do obstáculo, aumentado em grow metros; null se não o atravessa.
	 */
	const crossing = function(o, tx, tz, ax, az, grow)
	{
		// Eixos locais: frente (sen, cos) da rotação e direita (cos, -sen).
		const s = Math.sin(o.rot), c = Math.cos(o.rot);
		const local = (x, z) => ({ "u": (x - o.x) * c - (z - o.z) * s, "v": (x - o.x) * s + (z - o.z) * c });
		const a = local(tx, tz), b = local(ax, az);
		let t0 = 0, t1 = 1;
		for (const [p, q, h] of [[a.u, b.u - a.u, o.hw + grow], [a.v, b.v - a.v, o.hh + grow]])
		{
			if (Math.abs(q) < 1e-6)
			{
				if (p < -h || p > h)
					return null;
				continue;
			}
			let e0 = (-h - p) / q, e1 = (h - p) / q;
			if (e0 > e1)
				[e0, e1] = [e1, e0];
			t0 = Math.max(t0, e0);
			t1 = Math.min(t1, e1);
			if (t0 > t1)
				return null;
		}
		return [t0, t1];
	};

	// -------------------------------------------------------- paredes --

	/** Folga (m) entre o soldado e a parede; subida ou descida máxima (m por m) que se anda. */
	const WALL_GAP = 1.2;
	const MAX_SLOPE = 1;

	/** Metros livres em linha reta de (x, z) na direção (dx, dz), até dist: para em prédios e barrancos. */
	proto.FreeDistance = function(x, z, dx, dz, dist, obstacles)
	{
		const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
		const STEP = 2;
		let ground = cmpTerrain.GetGroundLevel(x, z);
		for (let d = STEP; d <= dist; d += STEP)
		{
			const next = cmpTerrain.GetGroundLevel(x + dx * d, z + dz * d);
			if (Math.abs(next - ground) > MAX_SLOPE * STEP)
			{
				dist = d - STEP;
				break;
			}
			ground = next;
		}
		if (dist <= 0)
			return 0;
		for (const o of obstacles || this.CoverObstacles(x, z, dist))
		{
			// Já dentro da folga (encostado na parede): só conta se for entrar nela.
			const near = crossing(o, x, z, x, z, WALL_GAP);
			if (near && crossing(o, x, z, x, z, 0))
				continue;
			const hit = crossing(o, x, z, x + dx * dist, z + dz * dist, near ? 0 : WALL_GAP);
			if (hit)
				dist = Math.max(0, dist * hit[0] - (near ? WALL_GAP : 0));
		}
		return dist;
	};

	/**
	 * Destino do passo do avatar: até dist metros na direção pedida, sem passar
	 * de paredes e barrancos (o motor daria a volta no quarteirão para chegar do
	 * outro lado). Encostado numa parede, desliza por ela; null se não há saída.
	 */
	proto.StepTarget = function(pos, dx, dz, dist)
	{
		const obstacles = this.CoverObstacles(pos.x, pos.z, dist);
		for (const a of [0, 0.4, -0.4, 0.8, -0.8, 1.1, -1.1])
		{
			const c = Math.cos(a), s = Math.sin(a);
			const ux = dx * c - dz * s, uz = dx * s + dz * c;
			const free = this.FreeDistance(pos.x, pos.z, ux, uz, dist, obstacles);
			if (free < 1.5)
				continue;
			return {
				"x": Math.max(4, Math.min(this.mapSize - 4, pos.x + ux * free)),
				"z": Math.max(4, Math.min(this.mapSize - 4, pos.z + uz * free)),
				"short": a != 0 || free < dist
			};
		}
		return null;
	};

	/** Lugar livre mais perto de (x, z), no mesmo nível do chão: fora de prédios e paredes. */
	proto.FreeSpot = function(x, z)
	{
		const REACH = 28;
		const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
		const level = cmpTerrain.GetGroundLevel(x, z);
		const obstacles = this.CoverObstacles(x, z, REACH + WALL_GAP);
		for (let r = 0; r <= REACH; r += 2)
			for (let i = 0; i < (r ? 12 : 1); ++i)
			{
				const px = x + r * Math.cos(i * Math.PI / 6), pz = z + r * Math.sin(i * Math.PI / 6);
				if (Math.abs(cmpTerrain.GetGroundLevel(px, pz) - level) < 3 &&
					!obstacles.some(o => crossing(o, px, pz, px, pz, WALL_GAP)))
					return { "x": px, "z": pz };
			}
		return { "x": x, "z": z };
	};

	/** Multiplicador de dano pela cobertura do alvo contra este atirador (1 = sem cobertura). */
	proto.CoverFactor = function(target, attacker)
	{
		const cmpT = Engine.QueryInterface(target, IID_Position);
		const cmpA = attacker !== undefined && attacker != INVALID_ENTITY && Engine.QueryInterface(attacker, IID_Position);
		if (!cmpT || !cmpA || !cmpT.IsInWorld() || !cmpA.IsInWorld() || Engine.QueryInterface(target, IID_Identity)?.HasClass("Structure"))
			return 1;
		const t = cmpT.GetPosition2D(), a = cmpA.GetPosition2D();
		if (this.Dist(a.x - t.x, a.y - t.y) < this.data.Cover.minAttackerDist)
			return 1;
		for (const o of this.CoverObstacles(t.x, t.y))
			if (o.ent != attacker && crossing(o, t.x, t.y, a.x, a.y, 0))
				return target == this.avatar ? this.data.Cover.player : this.data.Cover.npc;
		return 1;
	};

	const baseModify = proto.ModifyDamage;
	proto.ModifyDamage = function(target, amount, attacker)
	{
		let out = baseModify.call(this, target, amount, attacker);
		const now = this.Now();
		if (target == this.avatar)
		{
			if (now < this.jumpEnd)
				out *= this.data.LightMoves.jump.damageTaken;
			if (this.dashing)
				out *= this.data.LightMoves.dash.damageTaken;
		}
		const cover = this.CoverFactor(target, attacker);
		if (cover < 1)
		{
			out *= cover;
			if (target == this.avatar)
				this.coverHitAt = now;
		}
		// Alvos marcados pelo reconhecimento levam mais dano do jogador e dos aliados.
		if (this.marked.has(target) && now <= this.markedUntil && attacker !== undefined && attacker != INVALID_ENTITY &&
			Engine.QueryInterface(attacker, IID_Ownership)?.GetOwner() == this.HUMAN)
			out *= this.data.Support.recon.bonus;
		return out;
	};

	// ---------------------------------------------- pulo e arrancada ----

	/** Comando "fps-jump": só classes leves, em pé. */
	proto.Jump = function()
	{
		const J = this.data.LightMoves.jump;
		const now = this.Now();
		if (!this.cls.light || !this.AvatarAlive() || this.charging || this.dashing || this.crouched || now < this.nextJump)
			return;
		this.nextJump = now + J.cooldown;
		this.jumpStart = now;
		this.jumpEnd = now + J.duration;
		this.RefreshMove();
	};

	proto.RefreshMove = function()
	{
		const m = this.moveInput || { "dx": 0, "dz": 0, "sprint": false };
		// Move só renova o destino quando a direção muda: zera para forçar.
		this.move = { "dx": 0, "dz": 0, "sprint": false };
		this.Move(m.dx, m.dz, m.sprint, this.yaw);
	};

	proto.UpdateJump = function(now)
	{
		if (!this.jumpEnd)
			return;
		const cmpPos = this.avatar && Engine.QueryInterface(this.avatar, IID_Position);
		if (now >= this.jumpEnd || !this.AvatarAlive())
		{
			this.jumpEnd = 0;
			this.jumpH = 0;
			cmpPos?.SetHeightOffset(0);
			if (this.AvatarAlive())
				this.RefreshMove();
			return;
		}
		const J = this.data.LightMoves.jump;
		const t = (now - this.jumpStart) / J.duration;
		this.jumpH = 4 * J.height * t * (1 - t);
		cmpPos?.SetHeightOffset(this.jumpH);
	};

	/** Comando "fps-dash": arrancada contra o inimigo mais perto da mira. */
	proto.Dash = function(yaw)
	{
		const D = this.data.LightMoves.dash;
		const now = this.Now();
		if (!this.cls.light || !this.AvatarAlive() || this.charging || this.dashing || now < this.nextDash)
			return;
		if (isFinite(yaw))
			this.yaw = yaw;
		if (this.crouched)
			this.Crouch(false);
		const pos = this.AvatarPos();
		const fwd = new Vector2D(Math.sin(this.yaw), Math.cos(this.yaw));
		const cosCone = Math.cos(D.cone * Math.PI / 180);
		let best = INVALID_ENTITY, bestScore = -1;
		for (const ent of this.Enemies(new Vector2D(pos.x, pos.z), D.range))
		{
			const tp = Engine.QueryInterface(ent, IID_Position)?.GetPosition2D();
			if (!tp)
				continue;
			const d = new Vector2D(tp.x - pos.x, tp.y - pos.z);
			const len = d.length();
			const dot = len > 0.1 ? d.dot(fwd) / len : 1;
			if (dot < cosCone)
				continue;
			const score = dot * 2 - len / D.range;
			if (score > bestScore)
			{
				bestScore = score;
				best = ent;
			}
		}
		this.nextDash = now + D.cooldown;
		const free = this.FreeDistance(pos.x, pos.z, fwd.x, fwd.y, 18);
		this.dashing = { "target": best, "end": now + D.duration,
			"x": pos.x + fwd.x * free, "z": pos.z + fwd.y * free, "nextWalk": 0 };
		Engine.QueryInterface(this.avatar, IID_UnitMotion)?.SetSpeedMultiplier(D.speed);
		this.Message(best != INVALID_ENTITY ? "ARRANCADA!" : "ARRANCADA (sem alvo)", "ability");
	};

	proto.EndDash = function()
	{
		this.dashing = null;
		if (this.AvatarAlive())
		{
			Engine.QueryInterface(this.avatar, IID_UnitAI)?.Stop(false);
			this.RefreshMove();
		}
	};

	proto.UpdateDash = function(now)
	{
		const d = this.dashing;
		if (!d)
			return;
		if (now > d.end || !this.AvatarAlive())
		{
			this.EndDash();
			return;
		}
		const pos = this.AvatarPos();
		const tp = d.target != INVALID_ENTITY && this.IsHostile(d.target) && Engine.QueryInterface(d.target, IID_Position)?.GetPosition2D();
		const gx = tp ? tp.x : d.x, gz = tp ? tp.y : d.z;
		const dist = this.Dist(gx - pos.x, gz - pos.z);
		if (tp && dist <= 3.5)
		{
			// Chegou: golpe forte com a arma branca da classe e derruba.
			const D = this.data.LightMoves.dash;
			const m = this.data.Melee[this.cls.melee];
			const dmg = {};
			for (const k in m.damage)
				dmg[k] = m.damage[k] * D.damage;
			this.yaw = Math.atan2(gx - pos.x, gz - pos.z);
			this.MeleeSweep(dmg, Math.max(4, m.range), 70, true);
			this.Animate("attack_melee");
			this.nextMelee = now + m.cooldown;
			this.EndDash();
			return;
		}
		if (!tp && dist < 1.5)
		{
			this.EndDash();
			return;
		}
		if (now >= d.nextWalk)
		{
			d.nextWalk = now + 300;
			Engine.QueryInterface(this.avatar, IID_UnitAI)?.Walk(gx, gz, false);
		}
	};

	/** Inimigos leves de corpo a corpo disparam em corrida quando estão perto do alvo. */
	proto.UpdateRush = function()
	{
		const pos = this.AvatarPos();
		for (const ent of this.rushing)
			if (!Engine.QueryInterface(ent, IID_Position))
				this.rushing.delete(ent);
		if (!pos)
			return;
		for (const ent of this.enemies)
		{
			const cmpIdentity = Engine.QueryInterface(ent, IID_Identity);
			if (!cmpIdentity || !cmpIdentity.HasClass("FpsLight"))
				continue;
			const cmpAttack = Engine.QueryInterface(ent, IID_Attack);
			if (!cmpAttack || cmpAttack.GetAttackTypes().indexOf("Ranged") != -1)
				continue;
			const p = Engine.QueryInterface(ent, IID_Position)?.GetPosition2D();
			if (!p)
				continue;
			const d = this.Dist(p.x - pos.x, p.y - pos.z);
			const want = d < 30 && d > 3;
			if (want == this.rushing.has(ent))
				continue;
			Engine.QueryInterface(ent, IID_UnitMotion)?.SetSpeedMultiplier(want ? 1.5 : 1);
			if (want)
				this.rushing.add(ent);
			else
				this.rushing.delete(ent);
		}
	};

	// ------------------------------------------------------ apoio aéreo --

	const baseHandleDamage = proto.HandleDamage;
	proto.HandleDamage = function(target, attacker, killed)
	{
		baseHandleDamage.call(this, target, attacker, killed);
		if (!killed || attacker != this.avatar || attacker === undefined || this.supportFiring || target == this.avatar)
			return;
		const S = this.data.SupportScore;
		const cmpIdentity = Engine.QueryInterface(target, IID_Identity);
		const maxHp = Engine.QueryInterface(target, IID_Health)?.GetMaxHitpoints() || 0;
		let pts = S.kill;
		if (cmpIdentity?.HasClass("Structure"))
			pts = S.structure;
		else if (cmpIdentity?.HasClass("Boss"))
			pts = S.boss;
		else if (maxHp >= 800)
			pts = S.elite;
		++this.streak;
		if (this.streak % S.streak == 0)
		{
			pts += S.streakBonus;
			this.Message("S\u00e9rie de " + this.streak + " abates sem cair! +" + S.streakBonus + " pontos de apoio.", "info");
		}
		this.AddSupportPoints(pts);
	};

	proto.AddSupportPoints = function(pts)
	{
		const before = this.supportPoints;
		this.supportPoints = Math.min(this.data.SupportScore.max, this.supportPoints + pts);
		// Avisa quando um poder fica ao alcance pelos pontos.
		for (const id in this.data.Support)
		{
			const P = this.data.Support[id];
			if (before < P.cost && this.supportPoints >= P.cost)
				this.Message("Apoio dispon\u00edvel: " + P.key + " \u2014 " + this.race.support[id] + ".", "squad");
		}
	};

	const baseDeath = proto.HandleAvatarDeath;
	proto.HandleAvatarDeath = function()
	{
		this.streak = 0;
		this.supportPoints = Math.floor(this.supportPoints / 2);
		this.jumpEnd = 0;
		this.jumpH = 0;
		this.dashing = null;
		baseDeath.call(this);
	};

	proto.MissionTime = function()
	{
		return this.Now() - this.stats.start;
	};

	/** Comando "fps-support": poder de apoio aéreo no ponto mirado. */
	proto.Support = function(power, x, z, yaw)
	{
		const P = this.data.Support[power];
		if (!P || !this.AvatarAlive() || this.outcome)
			return;
		const now = this.Now();
		const name = this.race.support[power];
		const unlockIn = this.supportTest ? 0 : P.unlock - this.MissionTime();
		if (unlockIn > 0)
		{
			this.Message(name + ": liberado em " + Math.ceil(unlockIn / 1000) + " s de miss\u00e3o.", "info");
			return;
		}
		if (now < (this.supportReady[power] || 0))
		{
			this.Message(name + ": recarregando (" + Math.ceil((this.supportReady[power] - now) / 1000) + " s).", "info");
			return;
		}
		if (this.supportPoints < P.cost)
		{
			this.Message(name + ": faltam " + (P.cost - this.supportPoints) + " pontos de apoio (abata inimigos).", "info");
			return;
		}
		if (isFinite(yaw))
			this.yaw = yaw;
		const pos = this.AvatarPos();
		let d = new Vector2D(+x - pos.x, +z - pos.z);
		if (!isFinite(d.x) || !isFinite(d.y) || d.length() < 2)
			d = new Vector2D(Math.sin(this.yaw) * 40, Math.cos(this.yaw) * 40);
		if (d.length() > 160)
			d.normalize().mult(160);
		const tx = Math.max(8, Math.min(this.mapSize - 8, pos.x + d.x));
		const tz = Math.max(8, Math.min(this.mapSize - 8, pos.z + d.y));
		this.supportPoints -= P.cost;
		this.supportReady[power] = now + P.cooldown;
		const timer = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer);
		switch (power)
		{
		case "recon":
		{
			for (const ent of this.Enemies(new Vector2D(tx, tz), P.radius))
				this.marked.add(ent);
			this.markedUntil = now + P.duration;
			this.Flyby(tx, tz, this.yaw, 45);
			this.Message(name.toUpperCase() + "! " + this.marked.size + " inimigos marcados.", "ability");
			break;
		}
		case "strafe":
		{
			const dir = new Vector2D(Math.sin(this.yaw), Math.cos(this.yaw));
			const arrive = this.Flyby(tx, tz, this.yaw, 28);
			for (let i = 0; i < P.hits; ++i)
			{
				const k = i / (P.hits - 1) - 0.5;
				timer.SetTimeout(SYSTEM_ENTITY, IID_FpsMission, "SupportImpact", arrive - P.interval * P.hits / 2 + i * P.interval, {
					"x": tx + dir.x * k * P.length + randFloat(-1.5, 1.5), "z": tz + dir.y * k * P.length + randFloat(-1.5, 1.5),
					"radius": P.radius, "damage": P.damage, "from": { "dx": dir.x, "dz": dir.y, "h": 28 }, "sound": i % 3 == 0 });
			}
			this.Message(name.toUpperCase() + "!", "ability");
			break;
		}
		case "bombard":
		{
			const strike = { "x": tx, "z": tz, "at": now + P.delay, "name": name };
			this.strikes.push(strike);
			for (let i = 0; i < P.blasts; ++i)
			{
				const a = randFloat(0, 2 * Math.PI), r = i == 0 ? 0 : randFloat(2, P.spread);
				timer.SetTimeout(SYSTEM_ENTITY, IID_FpsMission, "SupportImpact", P.delay + i * 260, {
					"x": tx + Math.sin(a) * r, "z": tz + Math.cos(a) * r, "radius": P.radius, "damage": P.damage,
					"from": { "dx": 0, "dz": 0, "h": 90 }, "sound": true, "strike": i == P.blasts - 1 });
			}
			this.Message(name.toUpperCase() + " a caminho! Impacto em " + Math.round(P.delay / 1000) + " s \u2014 saia da \u00e1rea.", "ability");
			break;
		}
		}
	};

	/** Um impacto do apoio: rastro descendo do céu, explosão, dano em área. */
	proto.SupportImpact = function(data)
	{
		if (!this.active)
			return;
		const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
		const gy = cmpTerrain.GetGroundLevel(data.x, data.z);
		const f = data.from;
		this.LaunchTemp(new Vector3D(data.x - f.dx * f.h * 0.5, gy + f.h, data.z - f.dz * f.h * 0.5),
			new Vector3D(data.x, gy, data.z), 260, 1, "props/units/weapons/ammo/tracer_cannon.xml");
		this.supportFiring = true;
		try
		{
			AttackHelper.CauseDamageOverArea({
				"type": "Ranged",
				"attackData": { "Damage": data.damage },
				"attacker": this.avatar,
				"attackerOwner": this.HUMAN,
				"origin": new Vector2D(data.x, data.z),
				"radius": data.radius,
				"shape": "Circular",
				"friendlyFire": false
			});
		}
		finally
		{
			this.supportFiring = false;
		}
		this.Fx("special/w40k/fx_grenade", data.x, data.z, 2500);
		// Bombardeio: um anel de explosões em volta de cada impacto.
		if (data.radius >= 8)
			for (let k = 0; k < 4; ++k)
			{
				const a = k * Math.PI / 2 + randFloat(-0.4, 0.4), r = data.radius * 0.45;
				this.Fx("special/w40k/fx_grenade", data.x + Math.sin(a) * r, data.z + Math.cos(a) * r, 2500);
			}
		if (data.sound)
			Engine.QueryInterface(SYSTEM_ENTITY, IID_SoundManager)?.PlaySoundGroupAtPosition("attack/weapon/cannon_heavy.xml",
				new Vector3D(data.x, gy, data.z));
		const center = new Vector2D(data.x, data.z);
		for (const ent of this.Enemies(center, data.radius))
		{
			const tp = Engine.QueryInterface(ent, IID_Position)?.GetPosition2D();
			const d = tp && Vector2D.sub(tp, center);
			if (d && d.length() > 0.2)
				this.Knockback(ent, d.normalize(), 3);
		}
		if (data.strike)
			this.strikes = this.strikes.filter(s => this.Now() < s.at);
	};

	/** Aeronave cruzando o céu sobre (x, z) na direção yaw; devolve o tempo (ms) até passar sobre o ponto. */
	proto.Flyby = function(x, z, yaw, height)
	{
		const speed = 70, before = 160, after = 140;
		const ent = this.Spawn("special/w40k/fx_aircraft", 0, x - Math.sin(yaw) * before, z - Math.cos(yaw) * before, yaw);
		if (ent == INVALID_ENTITY)
			return 1500;
		Engine.QueryInterface(ent, IID_Position)?.SetHeightOffset(height);
		const now = this.Now();
		this.flights.push({ "ent": ent, "x0": x - Math.sin(yaw) * before, "z0": z - Math.cos(yaw) * before,
			"dx": Math.sin(yaw), "dz": Math.cos(yaw), "start": now, "end": now + (before + after) / speed * 1000, "speed": speed });
		return before / speed * 1000;
	};

	proto.UpdateFlights = function(now)
	{
		if (!this.flights.length)
			return;
		this.flights = this.flights.filter(f => {
			if (now >= f.end)
			{
				Engine.DestroyEntity(f.ent);
				return false;
			}
			const cmpPos = Engine.QueryInterface(f.ent, IID_Position);
			if (!cmpPos)
				return false;
			const s = (now - f.start) / 1000 * f.speed;
			const px = f.x0 + f.dx * s, pz = f.z0 + f.dz * s;
			if (px < 2 || pz < 2 || px > this.mapSize - 2 || pz > this.mapSize - 2)
				cmpPos.MoveOutOfWorld();
			else
				cmpPos.MoveTo(px, pz);
			return true;
		});
	};

	// ------------------------------------------------------- interface --

	const baseStatus = proto.GetStatus;
	proto.GetStatus = function()
	{
		const s = baseStatus.call(this);
		if (!s)
			return s;
		const now = this.Now();
		s.y -= this.jumpH || 0;
		s.light = !!this.cls.light;
		s.cover = this.coverNear;
		s.coverHitAgo = now - this.coverHitAt;
		s.jumpCd = Math.max(0, this.nextJump - now);
		s.jumping = now < this.jumpEnd;
		s.dashCd = Math.max(0, this.nextDash - now);
		s.dashing = !!this.dashing;
		const powers = {};
		for (const id in this.data.Support)
		{
			const P = this.data.Support[id];
			powers[id] = {
				"name": this.race.support[id], "key": P.key, "cost": P.cost,
				"unlockIn": this.supportTest ? 0 : Math.max(0, P.unlock - this.MissionTime()),
				"cd": Math.max(0, (this.supportReady[id] || 0) - now)
			};
		}
		s.support = { "points": this.supportPoints, "max": this.data.SupportScore.max, "streak": this.streak, "powers": powers };
		if (this.marked.size && now <= this.markedUntil)
			for (const ent of this.marked)
			{
				const p = Engine.QueryInterface(ent, IID_Position);
				if (s.markers.length >= 60 || !p || !p.IsInWorld() || !this.IsHostile(ent))
					continue;
				const v = p.GetPosition();
				s.markers.push({ "ent": ent, "kind": "spotted", "x": v.x, "y": v.y, "z": v.z, "name": "" });
			}
		const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
		for (const st of this.strikes)
			if (now < st.at)
				s.markers.unshift({ "kind": "strike", "x": st.x, "y": cmpTerrain.GetGroundLevel(st.x, st.z), "z": st.z,
					"name": st.name + " \u00b7 " + Math.ceil((st.at - now) / 1000) + " s" });
		return s;
	};
}
