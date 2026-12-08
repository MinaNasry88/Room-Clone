(event `self.ReceiveBeginPlay`
  (`self.EnableInput` (`GameplayStatics.GetPlayerController` 0))
  (set `self.Target` (`self.X`))
  (if (> (`self.DetentPitch`) 0.0)
    (set `self.Idx` (`KismetMathLibrary.Round` (/ (`self.X`) (`self.DetentPitch`)))))
  (if (`KismetSystemLibrary.IsValid` (`self.Part`))
    (set `self.BasePos` (- (`self.K2_GetActorLocation` (`self.Part`)) (* (`self.Axis`) (* (`self.X`) 100.0)))))
  (`self.ApplyPose`))

(event `self.ReceiveTick`
  (params (DeltaSeconds :type "Float (single-precision)"))
  (bind _returnvalue (`GameplayStatics.GetPlayerController` 0))
  (bind _over (`self.PointerOver`))
  (if (`self.Grabbed`)
    (if (`self.Linear`)
      (bind (_hit _coord) (`self.PointerSlide`))
      (if _hit
        (set `self.Target` (+ (`self.Target`) (- _coord (`self.LastPointer`))))
        (set `self.LastPointer` _coord))
      (else
        (bind (_hit_2 _angle _radius) (`self.PointerAngle`))
        (if _hit_2
          (if (> _radius (`self.MinTrackR`))
            (set `self.Target` (+ (`self.Target`) (`KismetMathLibrary.DegreesToRadians` (`KismetMathLibrary.NormalizeAxis` (- _angle (`self.LastPointer`)))))))
          (set `self.LastPointer` _angle)))))
  (if (`self.Grabbed`)
    (set `PlayerController.CurrentMouseCursor` "GrabHandClosed" _returnvalue)
    (set `self.Hovered` true)
    (elif (and _over (not (`self.Locked`)))
      (set `PlayerController.CurrentMouseCursor` "GrabHand" _returnvalue)
      (set `self.Hovered` true)
      (elif (`self.Hovered`)
        (set `self.Hovered` false)
        (set `PlayerController.CurrentMouseCursor` "Default" _returnvalue))))
  (set `self.Acc` (+ (`self.Acc`) (`KismetMathLibrary.FClamp` DeltaSeconds 0.0 0.05)))
  (while (>= (`self.Acc`) 0.004166666666666667)
    (`self.Step` 0.004166666666666667)
    (set `self.Acc` (- (`self.Acc`) 0.004166666666666667)))
  (`self.ApplyPose`))

(event `Key|LeftMouseButton` :consume false
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (not (`self.Locked`))
      (bind (_over _point) (`self.PointerOver`))
      (if _over
        (set `self.Grabbed` true)
        (set `self.Target` (`self.X`))
        (if (`self.Linear`)
          (set `self.GrabPoint` _point)
          (bind (_hit _coord) (`self.PointerSlide`))
          (set `self.LastPointer` _coord)
          (else
            (bind (_hit_2 _angle) (`self.PointerAngle`))
            (set `self.LastPointer` _angle))))))
  (:`Released`
    (set `self.Grabbed` false)))

(fn `ApplyPose`
  (if (`KismetSystemLibrary.IsValid` (`self.Part`))
    (if (`self.Linear`)
      (`self.K2_SetActorLocation` (`self.Part`) (+ (`self.BasePos`) (* (`self.Axis`) (* (`self.X`) 100.0))) false true)
      (elif (`self.Relative`)
        (`self.K2_SetActorRelativeRotation` (`self.Part`) (`KismetMathLibrary.RotatorFromAxisAndAngle` (`self.LocalAxis`) (`KismetMathLibrary.RadiansToDegrees` (`self.X`))) false false)
        (else
          (`self.K2_SetActorRotation` (`self.Part`) (`KismetMathLibrary.RotatorFromAxisAndAngle` (`self.Axis`) (`KismetMathLibrary.RadiansToDegrees` (`self.X`))) false))))))

(fn `Lock`
  (set `self.Locked` true)
  (set `self.Grabbed` false))

(fn `PointerAngle`
  (returns (Hit :type Boolean) (Angle :type "Float (double-precision)") (Radius :type "Float (double-precision)"))
  (locals (D :type "Vector Structure") (Denom :type "Float (double-precision)") (Right :type "Vector Structure"))
  (bind (_worldlocation _worlddirection _returnvalue) (`PlayerController.DeprojectMousePositionToWorld` (`GameplayStatics.GetPlayerController` 0)))
  (bind _returnvalue_2 (`self.K2_GetActorLocation` (`self.Part`)))
  (if (`KismetSystemLibrary.IsValid` (`self.Part`))
    (if _returnvalue
      (set `local.Denom` (`KismetMathLibrary.Dot_VectorVector` _worlddirection (`self.Axis`)))
      (if (< (`KismetMathLibrary.Abs` (`local.Denom`)) 0.0001)
        (return false 0.0 0.0)
        (else
          (set `local.D` (- (+ _worldlocation (* _worlddirection (/ (`KismetMathLibrary.Dot_VectorVector` (- _returnvalue_2 _worldlocation) (`self.Axis`)) (`local.Denom`)))) _returnvalue_2))
          (set `local.Right` (`KismetMathLibrary.Cross_VectorVector` (`self.Axis`) (`self.RefUp`)))
          (return true (`KismetMathLibrary.DegAtan2` (`KismetMathLibrary.Dot_VectorVector` (`local.D`) (`local.Right`)) (`KismetMathLibrary.Dot_VectorVector` (`local.D`) (`self.RefUp`))) (`KismetMathLibrary.VSize` (`local.D`)))))
      (else
        (return false 0.0 0.0)))
    (else
      (return false 0.0 0.0))))

(fn `PointerOver`
  (returns (Over :type Boolean) (Point :type "Vector Structure"))
  (bind (_hitresult _returnvalue) (`PlayerController.GetHitResultUnderCursorByChannel` (`GameplayStatics.GetPlayerController` 0) "TraceTypeQuery1" true))
  (bind (_bblockinghit _binitialoverlap _time _distance _location _impactpoint _normal _impactnormal _physmat _hitactor) (`GameplayStatics.BreakHitResult` _hitresult))
  (if (`KismetSystemLibrary.IsValid` (`self.Part`))
    (if (`self.Linear`)
      (if _returnvalue
        (if (`KismetSystemLibrary.IsValid` _hitactor)
          (if (and (== _hitactor (`self.Part`)) (not (`self.Suspended`)))
            (return true _impactpoint)
            (else
              (return false (0.0 0.0 0.0))))
          (else
            (return false (0.0 0.0 0.0))))
        (else
          (return false (0.0 0.0 0.0))))
      (else
        (bind (_hit _angle _radius) (`self.PointerAngle`))
        (return (and (and _hit (not (`self.Suspended`)) (>= _radius (`self.PickInner`)) (< _radius (`self.PickOuter`))) (or (not (`self.PickByTrace`)) (and _returnvalue (== _hitactor (`self.Part`))))) (0.0 0.0 0.0))))
    (else
      (return false (0.0 0.0 0.0)))))

(fn `PointerSlide`
  (returns (Hit :type Boolean) (Coord :type "Float (double-precision)"))
  (locals (Denom :type "Float (double-precision)"))
  (bind (_worldlocation _worlddirection _returnvalue) (`PlayerController.DeprojectMousePositionToWorld` (`GameplayStatics.GetPlayerController` 0)))
  (if _returnvalue
    (set `local.Denom` (`KismetMathLibrary.Dot_VectorVector` _worlddirection (`self.RefUp`)))
    (if (< (`KismetMathLibrary.Abs` (`local.Denom`)) 0.0001)
      (return false 0.0)
      (else
        (return true (/ (`KismetMathLibrary.Dot_VectorVector` (- (+ _worldlocation (* _worlddirection (/ (`KismetMathLibrary.Dot_VectorVector` (- (`self.GrabPoint`) _worldlocation) (`self.RefUp`)) (`local.Denom`)))) (`self.BasePos`)) (`self.Axis`)) 100.0))))
    (else
      (return false 0.0))))

(fn `SettledAt`
  (params (Modulus :type Integer) (Want :type Integer))
  (returns (Ok :type Boolean))
  (return (and (not (`self.Grabbed`)) (not (`self.Moving`)) (== (mod (+ (mod (`self.Idx`) (`local.Modulus`)) (`local.Modulus`)) (`local.Modulus`)) (`local.Want`)))))

(fn `Step`
  (params (Dt :type "Float (double-precision)"))
  (locals (F :type "Float (double-precision)") (Px :type "Float (double-precision)") (NewIdx :type Integer) (Sp :type "Float (double-precision)"))
  (if (`self.Locked`)
    (set `self.V` 0.0)
    (else
      (set `local.F` 0.0)
      (if (`self.Grabbed`)
        (set `local.F` (- (* (`self.HandK`) (- (`KismetMathLibrary.FClamp` (`self.Target`) (- (`self.MinX`) 0.0007) (+ (`self.MaxX`) 0.0007)) (`self.X`))) (* (`self.HandC`) (`self.V`)))))
      (if (> (`self.DetentPitch`) 0.0)
        (set `local.F` (- (`local.F`) (* (`self.DetentStrength`) (`KismetMathLibrary.Sin` (* (/ (`self.X`) (`self.DetentPitch`)) 6.283185307179586))))))
      (if (> (`self.SpringK`) 0.0)
        (set `local.F` (+ (`local.F`) (* (`self.SpringK`) (- (`self.SpringRest`) (`self.X`))))))
      (if (> (`self.Gravity`) 0.0)
        (set `local.F` (- (`local.F`) (* (`self.Gravity`) (`KismetMathLibrary.Sin` (`self.X`))))))
      (if (and (> (`self.HoldForce`) 0.0) (> (`KismetMathLibrary.Abs` (`self.X`)) (`self.HoldAt`)))
        (set `local.F` (+ (`local.F`) (* (`self.HoldForce`) (`KismetMathLibrary.SignOfFloat` (`self.X`))))))
      (set `local.F` (- (`local.F`) (* (`self.Damping`) (`self.V`))))
      (if (> (`self.Friction`) 0.0)
        (if (and (< (`KismetMathLibrary.Abs` (`self.V`)) 0.001) (<= (`KismetMathLibrary.Abs` (`local.F`)) (`self.Friction`)))
          (set `local.F` 0.0)
          (set `self.V` 0.0)
          (else
            (set `local.F` (- (`local.F`) (* (`self.Friction`) (select `bool` (> (`KismetMathLibrary.Abs` (`self.V`)) 0.001) :`false` (`KismetMathLibrary.SignOfFloat` (`local.F`)) :`true` (`KismetMathLibrary.SignOfFloat` (`self.V`)))))))))
      (set `local.Px` (`self.X`))
      (set `self.V` (+ (`self.V`) (* (`local.F`) (`local.Dt`))))
      (set `self.X` (+ (`self.X`) (* (`self.V`) (`local.Dt`))))
      (if (< (`self.X`) (`self.MinX`))
        (set `local.Sp` (- (`self.V`)))
        (set `self.X` (`self.MinX`))
        (if (> (`local.Sp`) (`self.BounceMin`))
          (set `self.V` (* (`local.Sp`) (`self.Restitution`)))
          (`GameplayStatics.PlaySound2D` (`self.LimitSound`) (* (`self.LimitVolume`) (`KismetMathLibrary.FClamp` (* (`local.Sp`) 2.5) 0.15)))
          (else
            (set `self.V` 0.0)))
        (elif (> (`self.X`) (`self.MaxX`))
          (set `local.Sp` (`self.V`))
          (set `self.X` (`self.MaxX`))
          (if (> (`local.Sp`) (`self.BounceMin`))
            (set `self.V` (* (- (`local.Sp`)) (`self.Restitution`)))
            (`GameplayStatics.PlaySound2D` (`self.LimitSound`) (* (`self.LimitVolume`) (`KismetMathLibrary.FClamp` (* (`local.Sp`) 2.5) 0.15)))
            (else
              (set `self.V` 0.0)))))
      (if (> (`self.DetentPitch`) 0.0)
        (set `local.NewIdx` (`KismetMathLibrary.Round` (/ (`self.X`) (`self.DetentPitch`))))
        (if (!= (`local.NewIdx`) (`self.Idx`))
          (set `self.Idx` (`local.NewIdx`))
          (`GameplayStatics.PlaySound2D` (`self.ClickSound`) (* (`self.ClickVolume`) (`KismetMathLibrary.FClamp` (+ 0.45 (* (`KismetMathLibrary.Abs` (`self.V`)) 0.15)) 0.4)) (`self.ClickPitch`))))
      (if (> (`KismetMathLibrary.Abs` (- (`self.X`) (`local.Px`))) 1e-07)
        (set `self.Still` 0.0)
        (set `self.Moving` true)
        (else
          (set `self.Still` (+ (`self.Still`) (`local.Dt`)))
          (if (and (`self.Moving`) (not (`self.Grabbed`)) (> (`self.Still`) 0.12))
            (set `self.Moving` false)))))))

(fn `Unlock`
  (params (Kick :type "Float (double-precision)"))
  (set `self.Locked` false)
  (set `self.V` (+ (`self.V`) (`local.Kick`))))

(fn `UserConstructionScript`)
