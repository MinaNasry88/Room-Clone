(event `self.ReceiveBeginPlay`
  (`self.EnableInput` (`GameplayStatics.GetPlayerController` 0)))

(event `Key|LeftMouseButton` :consume false
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (bind _over (`self.PointerOver`))
    (bind _asbp_vesper_controller (cast `/Game/Vesper/Blueprints/BP_VesperController` (`GameplayStatics.GetPlayerController` 0)))
    (if (and _over (not (`/Game/Vesper/Blueprints/BP_VesperController.Lifting` _asbp_vesper_controller)) (not (`/Game/Vesper/Blueprints/BP_VesperController.Inspecting` _asbp_vesper_controller)))
      (`/Game/Vesper/Blueprints/BP_VesperController.ShowCaption` _asbp_vesper_controller (`self.Line`) (`self.Seconds`)))))

(event `self.ReceiveTick`
  (params (DeltaSeconds :type "Float (single-precision)"))
  (bind _returnvalue (`GameplayStatics.GetPlayerController` 0))
  (bind _over (`self.PointerOver`))
  (if _over
    (set `PlayerController.CurrentMouseCursor` "Hand" _returnvalue)
    (set `self.Hovered` true)
    (elif (`self.Hovered`)
      (set `self.Hovered` false)
      (set `PlayerController.CurrentMouseCursor` "Default" _returnvalue))))

(fn `PointerOver`
  (returns (Over :type Boolean))
  (bind (_hitresult _returnvalue) (`PlayerController.GetHitResultUnderCursorByChannel` (`GameplayStatics.GetPlayerController` 0) "TraceTypeQuery1" true))
  (bind (_bblockinghit _binitialoverlap _time _distance _location _impactpoint _normal _impactnormal _physmat _hitactor) (`GameplayStatics.BreakHitResult` _hitresult))
  (if (and (`KismetSystemLibrary.IsValid` (`self.Item`)) _returnvalue (`KismetSystemLibrary.IsValid` _hitactor))
    (return (or (== _hitactor (`self.Item`)) (== (`self.GetAttachParentActor` _hitactor) (`self.Item`))))
    (else
      (return false))))

(fn `UserConstructionScript`)
