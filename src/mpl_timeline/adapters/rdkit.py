"""RDKit molecules as native vector timeline content."""

from __future__ import annotations

from ..svg import SVGContent


class MoleculeContent(SVGContent):
    """Render a SMILES string or RDKit molecule as SVG paths."""

    def __init__(
        self,
        molecule,
        *,
        abbreviation: str | None = None,
        canvas: tuple[int, int] = (520, 180),
        width: float = 145.0,
        kekulize: bool = True,
    ) -> None:
        try:
            from rdkit import Chem
            from rdkit.Chem import rdDepictor
            from rdkit.Chem.Draw import rdMolDraw2D
        except ImportError as exc:
            raise ImportError("MoleculeContent requires mpl-timeline[rdkit]") from exc
        if isinstance(molecule, str):
            molecule = Chem.MolFromSmiles(molecule)
            if molecule is None:
                raise ValueError("Unable to parse the supplied SMILES string")
        molecule = Chem.Mol(molecule)
        rdDepictor.Compute2DCoords(molecule)
        drawer = rdMolDraw2D.MolDraw2DSVG(*canvas)
        options = drawer.drawOptions()
        options.clearBackground = False
        options.padding = 0.04
        options.bondLineWidth = 1.6
        options.useBWAtomPalette()
        if abbreviation is not None:
            dummy_atoms = [atom for atom in molecule.GetAtoms() if atom.GetAtomicNum() == 0]
            if len(dummy_atoms) != 1:
                raise ValueError("abbreviation requires exactly one dummy attachment atom")
            options.atomLabels[dummy_atoms[0].GetIdx()] = abbreviation
        drawer.DrawMolecule(molecule)
        drawer.FinishDrawing()
        height = width * canvas[1] / canvas[0]
        super().__init__(drawer.GetDrawingText(), width=width, height=height)
