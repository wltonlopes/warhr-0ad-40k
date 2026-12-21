/**
 * Limite de inclinação das construções (warhr).
 *
 * O motor não aplaina o terreno durante a partida (só o editor Atlas muda o
 * relevo). Cada prédio tem uma base que desce para dentro do chão
 * (tools/civs/gen_civs.py, plinth): em encosta ele parece assentado num
 * patamar cortado no morro. Para a base sempre cobrir o desnível, a obra é
 * recusada quando a diferença entre o ponto mais alto e o mais baixo do chão
 * sob a planta passa de MaxGroundDrop (mesma fórmula da profundidade da base
 * em gen_civs.py). Muralhas e paliçadas não entram na conta.
 */
{
	const checkPlacement = BuildRestrictions.prototype.CheckPlacement;

	/** Pontos medidos por lado da planta. */
	BuildRestrictions.prototype.SLOPE_SAMPLES = 5;

	/** Desnível permitido: 2 + 20% da maior medida da planta, de 3 a 10. */
	BuildRestrictions.prototype.MaxGroundDrop = function(size)
	{
		return Math.max(3, Math.min(10, 2 + 0.2 * size));
	};

	/** Diferença de altura do chão sob a planta, ou undefined se não der para medir. */
	BuildRestrictions.prototype.GetGroundDrop = function()
	{
		const cmpFootprint = Engine.QueryInterface(this.entity, IID_Footprint);
		const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
		const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
		if (!cmpFootprint || !cmpPosition || !cmpPosition.IsInWorld() || !cmpTerrain)
			return undefined;
		const shape = cmpFootprint.GetShape();
		const half = shape.type == "circle" ? { "x": shape.radius, "z": shape.radius } : { "x": shape.width / 2, "z": shape.depth / 2 };
		const centre = cmpPosition.GetPosition2D();
		const angle = cmpPosition.GetRotation().y;
		const sin = Math.sin(angle);
		const cos = Math.cos(angle);
		const n = this.SLOPE_SAMPLES;
		let low = Infinity;
		let high = -Infinity;
		for (let i = 0; i < n; ++i)
			for (let j = 0; j < n; ++j)
			{
				const u = (2 * i / (n - 1) - 1) * half.x;
				const v = (2 * j / (n - 1) - 1) * half.z;
				if (shape.type == "circle" && u * u + v * v > shape.radius * shape.radius)
					continue;
				const height = cmpTerrain.GetGroundLevel(centre.x + u * cos + v * sin, centre.y - u * sin + v * cos);
				low = Math.min(low, height);
				high = Math.max(high, height);
			}
		return { "drop": high - low, "size": 2 * Math.max(half.x, half.z) };
	};

	BuildRestrictions.prototype.CheckPlacement = function()
	{
		const result = checkPlacement.call(this);
		if (!result.success)
			return result;
		const cmpIdentity = Engine.QueryInterface(this.entity, IID_Identity);
		if (cmpIdentity && (cmpIdentity.HasClass("Wall") || cmpIdentity.HasClass("Palisade")))
			return result;
		const ground = this.GetGroundDrop();
		if (!ground || ground.drop <= this.MaxGroundDrop(ground.size))
			return result;
		result.success = false;
		result.message = markForTranslation("%(name)s n\u00e3o pode ser constru\u00eddo em terreno t\u00e3o inclinado");
		return result;
	};
}
